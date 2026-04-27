import time
from app.ingestion.eia_client import EIAClient
from app.validation.validator import DataValidator
from app.transformation.transformer import DataTransformer
from app.loaders.mongodb_loader import MongoDBLoader


def main():
    start = time.time()
    print("🚀 Starting Energy Data Pipeline...")

    client = EIAClient()
    raw_data = client.fetch_petroleum_prices(limit=100)
    print(f"📥 Fetched {len(raw_data)} records from EIA")

    validator = DataValidator()
    is_valid, report = validator.validate_eia_data(raw_data)
    print(f"📊 Validation: {report['valid_count']}/{report['total_input']} records passed")

    if not is_valid:
        print("❌ Validation failed — aborting pipeline")
        return

    transformer = DataTransformer()
    df = transformer.transform(raw_data)
    print(f"🔄 Transformed {len(df)} records")

    loader = MongoDBLoader()
    if not loader.connect():
        print("❌ Could not connect to MongoDB")
        return

    loader.load_raw(raw_data)
    loader.upsert_curated("fuel_prices", df.to_dict("records"))
    loader.close()

    elapsed = round(time.time() - start, 2)
    print(f"✅ Pipeline complete — {len(df)} records loaded in {elapsed}s")


if __name__ == "__main__":
    main()
