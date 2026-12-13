import sqlite3
import pandas as pd

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset"


conn = sqlite3.connect(DATASET / "ad_limits.sqlite")

limits = pd.read_sql_query(
    "SELECT * FROM ad_limits",
    conn
)

conn.close()

print("=" * 75)
print("AD LIMIT HISTORY")
print("=" * 75)

for ad_id in ["ad_09", "ad_11"]:

    print(f"\nAD: {ad_id}")
    print("-" * 75)

    rows = limits[
        limits["ad_id"] == ad_id
    ].sort_values(
        ["reported_on", "effective_on"]
    )

    if rows.empty:
        print("No ad-limit records found.")
    else:
        print(rows.to_string(index=False))


print("\n" + "=" * 75)
print("ALL CASE 36 SCOPE LIMITS")
print("=" * 75)

print(
    limits[
        limits["scope_id"] == "scope_1379"
    ].to_string(index=False)
)