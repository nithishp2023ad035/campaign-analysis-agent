import sqlite3
import pandas as pd

DB_PATH = "dataset/ad_limits.sqlite"

conn = sqlite3.connect(DB_PATH)

limits = pd.read_sql_query(
    "SELECT * FROM ad_limits",
    conn
)

conn.close()

print("=" * 75)
print("AD LIMIT STRUCTURE")
print("=" * 75)

print("\nCOLUMNS:")
print(limits.columns.tolist())

print("\nFIRST 15 RECORDS:")
print(limits.head(15).to_string(index=False))

print("\nNULL COUNTS:")
print(limits.isnull().sum())

print("\nDATE RANGE:")
for column in ["effective_on", "reported_on"]:
    if column in limits.columns:
        print(
            column,
            limits[column].min(),
            "to",
            limits[column].max()
        )

print("\nSHARED LIMIT EXAMPLES:")
if "limit_id" in limits.columns:
    counts = limits.groupby("limit_id").size()
    shared_ids = counts[counts > 1].index

    print(
        limits[limits["limit_id"].isin(shared_ids)]
        .head(20)
        .to_string(index=False)
    )

print("\nCOMPLETED")