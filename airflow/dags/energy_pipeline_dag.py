from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator


default_args = {
    "owner": "airflow",
    "depends_on_past": False,
    "start_date": datetime(2026, 1, 1),
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


def run_pipeline():
    # Imports are inside the function so Airflow does not try to resolve them
    # at parse time — they are resolved at runtime when PYTHONPATH=/opt/airflow
    # makes the app package available.
    from app.ingestion.eia_client import EIAClient
    from app.validation.validator import DataValidator
    from app.transformation.transformer import DataTransformer
    from app.loaders.mongodb_loader import MongoDBLoader

    print("🚀 Starting Energy Pipeline...")

    client = EIAClient()
    raw_data = client.fetch_petroleum_prices(limit=200)
    print(f"📥 Fetched {len(raw_data)} raw records from EIA")

    validator = DataValidator()
    is_valid, report = validator.validate_eia_data(raw_data)
    print(f"📊 Validation report: {report}")

    if not is_valid:
        raise ValueError("Data validation failed — no valid records to process")

    transformer = DataTransformer()
    df = transformer.transform(raw_data)
    print(f"🔄 Transformed {len(df)} records")

    loader = MongoDBLoader()
    if not loader.connect():
        raise ConnectionError("Failed to connect to MongoDB")

    loader.load_raw(raw_data)
    loader.upsert_curated("fuel_prices", df.to_dict("records"))
    loader.close()

    print(f"✅ Pipeline complete — {len(df)} curated records loaded")


with DAG(
    dag_id="energy_pipeline",
    default_args=default_args,
    schedule_interval="0 3 * * *",
    catchup=False,
    description="EIA petroleum spot price ingestion pipeline",
    tags=["energy", "eia", "mongodb"],
) as dag:
    pipeline_task = PythonOperator(
        task_id="run_pipeline",
        python_callable=run_pipeline,
    )
