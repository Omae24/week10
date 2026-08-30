#!/usr/bin/env python3
"""
Generates sample operational CSV data for demoing Ops Data Guardian.
Creates two files:
  sample_data/daily_ops_clean.csv   -> passes all checks
  sample_data/daily_ops_issues.csv  -> contains intentional data issues
Dates are generated relative to "today" so the freshness check behaves
correctly no matter when you run the demo.
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "sample_data"
OUT_DIR.mkdir(exist_ok=True)

REGIONS = ["North", "South", "East", "West"]
STATUSES = ["completed", "pending", "cancelled", "refunded"]

today = datetime.now()


def write_clean():
    rows = []
    for i in range(40):
        d = today - timedelta(days=random.choice([0, 1]))
        rows.append({
            "date": d.strftime("%Y-%m-%d"),
            "region": random.choice(REGIONS),
            "order_id": f"ORD-{1000 + i}",
            "units_sold": random.randint(1, 500),
            "revenue": round(random.uniform(10, 5000), 2),
            "status": random.choice(STATUSES),
        })
    path = OUT_DIR / "daily_ops_clean.csv"
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {path}")


def write_with_issues():
    rows = []
    for i in range(40):
        d = today - timedelta(days=random.choice([0, 1]))
        rows.append({
            "date": d.strftime("%Y-%m-%d"),
            "region": random.choice(REGIONS),
            "order_id": f"ORD-{2000 + i}",
            "units_sold": random.randint(1, 500),
            "revenue": round(random.uniform(10, 5000), 2),
            "status": random.choice(STATUSES),
        })

    # Inject issues on purpose:
    rows[3]["units_sold"] = ""          # missing value
    rows[7]["revenue"] = -250.0         # out of range (negative revenue)
    rows[12]["status"] = "shipped"      # invalid status value
    rows[20] = dict(rows[19])           # duplicate row (same key columns)
    rows[25]["units_sold"] = 999999     # out of range (too high)
    stale = (today - timedelta(days=10)).strftime("%Y-%m-%d")
    for r in rows:
        r["date"] = stale  # make ALL data stale to trip the freshness check

    path = OUT_DIR / "daily_ops_issues.csv"
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {path}")


if __name__ == "__main__":
    write_clean()
    write_with_issues()
