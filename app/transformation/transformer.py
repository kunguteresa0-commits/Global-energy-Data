import pandas as pd
from datetime import datetime, timezone


class DataTransformer:
    COLUMN_MAP = {
        "period": "date",
        "value": "price",
        "area-name": "country",
        "units": "unit",
        "product-name": "product_name",
        "series-description": "series_description",
    }

    def transform(self, records):
        if not records:
            return pd.DataFrame()

        df = pd.DataFrame(records)

        rename_targets = {k: v for k, v in self.COLUMN_MAP.items() if k in df.columns}
        df.rename(columns=rename_targets, inplace=True)

        if "price" in df.columns:
            df["price"] = pd.to_numeric(df["price"], errors="coerce")

        # EIA petroleum spot uses weekly YYYY-MM-DD periods — parse all common formats
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.strftime("%Y-%m-%d")

        if "country" not in df.columns:
            df["country"] = "United States"
        else:
            df["country"] = df["country"].fillna("United States")

        df["source"] = "EIA"
        df["currency"] = "USD"
        df["processed_at"] = datetime.now(timezone.utc).isoformat()
        df["batch_id"] = datetime.now().strftime("%Y-%m-%d")

        df.dropna(subset=["date", "price"], inplace=True)
        df.reset_index(drop=True, inplace=True)

        return df
