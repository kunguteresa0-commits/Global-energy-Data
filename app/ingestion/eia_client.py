import os
import requests
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()


class EIAClient:
    def __init__(self):
        self.api_key = os.getenv("EIA_API_KEY")
        self.base_url = "https://api.eia.gov/v2/"

    def fetch_petroleum_prices(self, limit=100):
        """
        Fetches weekly petroleum spot prices from the EIA v2 API.
        Endpoint: /v2/petroleum/pri/spt/data/
        Period format returned: YYYY-MM-DD (weekly).
        """
        url = f"{self.base_url}petroleum/pri/spt/data/"
        params = {
            "api_key": self.api_key,
            "frequency": "weekly",
            "sort[0][column]": "period",
            "sort[0][direction]": "desc",
            "length": limit,
        }
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()

        data = response.json().get("response", {}).get("data", [])

        ingested_at = datetime.now(timezone.utc).isoformat()
        batch_id = datetime.now().strftime("%Y-%m-%d")

        for record in data:
            record["source"] = "EIA"
            record["product_type"] = "fuel"
            record["ingested_at"] = ingested_at
            record["batch_id"] = batch_id

        return data
