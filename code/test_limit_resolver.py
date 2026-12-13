
import sqlite3
import pandas as pd

from agent.limit_resolver import resolve_ad_limit


DB_PATH = "dataset/ad_limits.sqlite"

conn = sqlite3.connect(DB_PATH)

limits = pd.read_sql_query(
    "SELECT * FROM ad_limits",
    conn
)

conn.close()


print("=" * 75)
print("AD LIMIT RESOLVER TEST")
print("=" * 75)


# Test 1: Case 36 scope with no explicit ad limit
print("\nTEST 1: Case 36")

result = resolve_ad_limit(
    limits,
    "scope_1379",
    "ad_09",
    "2026-12-16"
)

print(result)


# Test 2: Updated zero-capacity approval
print("\nTEST 2: Updated approval")

result = resolve_ad_limit(
    limits,
    "scope_1017",
    "ad_50",
    "2026-12-16"
)

print(result)


# Test 3: Future release must not be used early
print("\nTEST 3: Future release")

result = resolve_ad_limit(
    limits,
    "scope_1017",
    "ad_50",
    "2026-12-15"
)

print(result)


# Test 4: Remaining capacity is tighter than max spend
print("\nTEST 4: Remaining capacity")

result = resolve_ad_limit(
    limits,
    "scope_110",
    "ad_12",
    "2026-06-05"
)

print(result)


print("\nTESTS COMPLETED")
