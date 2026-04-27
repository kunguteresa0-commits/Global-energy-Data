import os
import sys

# Ensure the project root is on the path so `app.*` imports resolve
# whether running locally or inside the Docker container (PYTHONPATH=/app).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, render_template, request
import pandas as pd
import plotly.express as px
from datetime import datetime, timedelta
from app.loaders.mongodb_loader import MongoDBLoader

app = Flask(__name__)


@app.route("/")
def index():
    days = request.args.get("days", 30, type=int)
    loader = MongoDBLoader()
    prices = []
    chart_html = ""

    if loader.connect():
        collection = loader.db["fuel_prices"]
        query = {}
        if days > 0:
            cutoff = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")
            query["date"] = {"$gte": cutoff}

        docs = list(collection.find(query, {"_id": 0}).sort("date", -1).limit(500))
        loader.close()

        if docs:
            df = pd.DataFrame(docs)
            if "price" in df.columns:
                df["price"] = pd.to_numeric(df["price"], errors="coerce")

            prices = df.head(30).to_dict("records")

            chart_df = df.sort_values("date").tail(80) if "date" in df.columns else df.tail(80)
            if not chart_df.empty and "date" in chart_df.columns and "price" in chart_df.columns:
                fig = px.line(
                    chart_df,
                    x="date",
                    y="price",
                    color="country" if "country" in chart_df.columns else None,
                    title="Energy Price Trends (EIA)",
                    labels={"price": "Price (USD)", "date": "Date"},
                )
                chart_html = fig.to_html(full_html=False)

    return render_template(
        "index.html",
        prices=prices,
        chart_html=chart_html,
        current_filter=days,
        last_updated=datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
