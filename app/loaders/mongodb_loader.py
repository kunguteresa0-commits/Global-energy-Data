import os
from datetime import datetime, timezone
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from dotenv import load_dotenv

load_dotenv()


class MongoDBLoader:
    def __init__(self):
        # Inside Docker, MONGODB_URI is set to mongodb://mongo:27017/ via docker-compose.
        # Locally, it falls back to localhost.
        self.uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
        self.db_name = os.getenv("DB_NAME", "energy_db")
        self.client = None
        self.db = None

    def connect(self):
        try:
            self.client = MongoClient(self.uri, serverSelectionTimeoutMS=5000)
            self.client.server_info()
            self.db = self.client[self.db_name]
            print("✅ Connected to MongoDB")
            return True
        except ConnectionFailure as e:
            print(f"❌ MongoDB connection failed: {e}")
            return False

    def load_raw(self, records):
        if not records:
            print("⚠️  No raw records to insert")
            return
        collection = self.db["raw_api_data"]
        for record in records:
            if "ingested_at" not in record:
                record["ingested_at"] = datetime.now(timezone.utc).isoformat()
        result = collection.insert_many(records)
        print(f"✅ Inserted {len(result.inserted_ids)} raw records")

    def upsert_curated(self, collection_name, records):
        if not records:
            print("⚠️  No curated records to upsert")
            return
        collection = self.db[collection_name]
        upserted = 0
        errors = 0
        for record in records:
            try:
                country = record.get("country") or record.get("area-name", "Unknown")
                product_type = record.get("product_type", "fuel")
                period = record.get("date") or record.get("period", "")
                unit = record.get("unit", "")
                source = record.get("source", "EIA")
                business_key = f"{country}_{product_type}_{period}_{unit}_{source}"

                collection.update_one(
                    {"business_key": business_key},
                    {"$set": {**record, "business_key": business_key}},
                    upsert=True,
                )
                upserted += 1
            except Exception as e:
                print(f"❌ Upsert error: {e}")
                errors += 1

        suffix = f", {errors} errors" if errors else ""
        print(f"✅ Upserted {upserted} records to '{collection_name}'{suffix}")

    def close(self):
        if self.client:
            self.client.close()


if __name__ == "__main__":
    loader = MongoDBLoader()
    print("Connected:", loader.connect())
    loader.close()
