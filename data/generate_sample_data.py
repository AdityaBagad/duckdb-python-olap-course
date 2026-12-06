"""
Generates synthetic e-commerce telemetry data across Parquet, CSV, and JSON
formats to simulate multi-source ingestion pipelines.
"""

from datetime import datetime, timedelta
import json
from pathlib import Path
import random
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

DATA_DIR = Path(__file__).parent
DATA_DIR.mkdir(parents=True, exist_ok=True)


def generate_datasets(num_rows: int = 100_000) -> None:
    random.seed(42)
    base_time = datetime(2026, 1, 1)

    regions = ["NA", "EU", "APAC", "LATAM"]
    categories = ["Compute", "Storage", "Networking", "Analytics", "Security"]

    # 1. Generate Fact Table (Parquet) - Partitioned by Region
    records = []
    for i in range(num_rows):
        records.append({
            "event_id": f"evt_{i:07d}",
            "user_id": random.randint(1000, 9999),
            "region": random.choice(regions),
            "category": random.choice(categories),
            "amount_usd": round(random.uniform(5.0, 2500.0), 2),
            "event_ts": base_time + timedelta(seconds=random.randint(0, 86400 * 90)),
        })

    df = pd.DataFrame(records)
    table = pa.Table.from_pandas(df)
    pq.write_to_dataset(
        table,
        root_path=DATA_DIR / "events_parquet",
        partition_cols=["region"],
        existing_data_behavior="delete_matching",
    )

    # 2. Generate Dimension Table (CSV)
    users = [
        {
            "user_id": uid,
            "tier": random.choice(["Free", "Pro", "Enterprise"]),
            "signup_date": (base_time - timedelta(days=random.randint(1, 730))).strftime("%Y-%m-%d"),
        }
        for uid in range(1000, 10000)
    ]
    pd.DataFrame(users).to_csv(DATA_DIR / "users.csv", index=False)

    # 3. Generate Metadata Config (Newline-Delimited JSON)
    categories_meta = [
        {"category": "Compute", "sla_tier": 1, "margin_pct": 0.65},
        {"category": "Storage", "sla_tier": 1, "margin_pct": 0.72},
        {"category": "Networking", "sla_tier": 2, "margin_pct": 0.58},
        {"category": "Analytics", "sla_tier": 1, "margin_pct": 0.80},
        {"category": "Security", "sla_tier": 1, "margin_pct": 0.78},
    ]
    with open(DATA_DIR / "categories.jsonl", "w", encoding="utf-8") as f:
        for row in categories_meta:
            f.write(json.dumps(row) + "\n")

    print(f"Generated {num_rows:,} events and dimension tables in {DATA_DIR.resolve()}")


if __name__ == "__main__":
    generate_datasets()