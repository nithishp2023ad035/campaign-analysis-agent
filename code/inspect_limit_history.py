
import sqlite3
import pandas as pd

DB_PATH = "dataset/ad_limits.sqlite"

conn = sqlite3.connect(DB_PATH)

limits = pd.read_sql_query(
    "SELECT * FROM ad_limits",
    conn
)

conn.close()

limits["effective_on"] = pd.to_datetime(limits["effective_on"])
limits["reported_on"] = pd.to_datetime(limits["reported_on"])

print("=" * 80)
print("LIMIT HISTORY ANALYSIS")
print("=" * 80)

# 1. Repeated scope + ad combinations
print("\n1. SCOPE + AD COMBINATIONS WITH MULTIPLE RECORDS")

history = (
    limits.groupby(["scope_id", "ad_id"])
    .size()
    .reset_index(name="record_count")
)

repeated = history[history["record_count"] > 1]

print("Repeated combinations:", len(repeated))

if not repeated.empty:
    for _, row in repeated.head(15).iterrows():

        records = limits[
            (limits["scope_id"] == row["scope_id"]) &
            (limits["ad_id"] == row["ad_id"])
        ].sort_values(["reported_on", "effective_on"])

        print("\n", row["scope_id"], row["ad_id"])
        print(
            records[
                [
                    "max_spend_usd",
                    "remaining_capacity",
                    "effective_on",
                    "reported_on",
                    "reason"
                ]
            ].to_string(index=False)
        )

# 2. Records with remaining capacity
print("\n2. RECORDS WITH REMAINING CAPACITY")

available = limits[
    limits["remaining_capacity"].notna()
]

print(available.to_string(index=False))

# 3. Reasons mentioning shared caps
print("\n3. SHARED-CAP REFERENCES")

shared = limits[
    limits["reason"].str.contains(
        "shared|combined|both variants|together",
        case=False,
        na=False
    )
]

print(shared.to_string(index=False))

# 4. Zero spending limits
print("\n4. ZERO-SPEND LIMITS")

zero = limits[limits["max_spend_usd"] == 0]

print("Zero-limit records:", len(zero))
print(zero.head(20).to_string(index=False))

# 5. Completion
print("\nANALYSIS COMPLETED")
