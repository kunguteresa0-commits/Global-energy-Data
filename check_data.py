import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.loaders.mongodb_loader import MongoDBLoader


def check_data():
    loader = MongoDBLoader()
    if not loader.connect():
        print("❌ Could not connect to MongoDB")
        return

    db = loader.db

    print("📊 DATA SUMMARY")
    print("=" * 50)
    print(f"Raw records : {db['raw_api_data'].count_documents({})}")
    print(f"Fuel prices : {db['fuel_prices'].count_documents({})}")

    latest = list(db["fuel_prices"].find().sort("date", -1).limit(5))
    if latest:
        print("\nLatest 5 records:")
        for item in latest:
            print(f"  {item.get('date')} | ${item.get('price')} | {item.get('country', 'N/A')} | {item.get('unit', 'N/A')}")

    loader.close()


if __name__ == "__main__":
    check_data()
