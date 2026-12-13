import sqlite3
import pandas as pd

DB = "dataset/case_scopes.sqlite"
LIMIT_DB = "dataset/ad_limits.sqlite"

requests = pd.read_csv("dataset/marketing_requests.csv")

test_cases = [
    "case_82",
    "case_143",
    "case_207",
    "case_333",
    "case_515"
]

conn = sqlite3.connect(DB)
limit_conn = sqlite3.connect(LIMIT_DB)

scopes = pd.read_sql_query(
    "SELECT * FROM case_scopes", conn
)

limits = pd.read_sql_query(
    "SELECT * FROM ad_limits", limit_conn
)

print("=" * 85)
print("ALLOCATION CONSTRAINT INSPECTION")
print("=" * 85)

for case_id in test_cases:

    request = requests[requests["case_id"] == case_id]

    if request.empty:
        continue

    request = request.iloc[0]

    case_scopes = scopes[
        (scopes["case_id"] == case_id) &
        (scopes["eligible"] == 1)
    ]

    print(f"\n{'=' * 65}")
    print("CASE:", case_id)

    print("\nREQUEST DETAILS:")
    print(request.to_dict())

    print("\nELIGIBLE SCOPES:")
    print(case_scopes.to_string(index=False))

    print("\nAD LIMIT RECORDS:")

    for _, scope in case_scopes.iterrows():

        scope_limits = limits[
            limits["scope_id"] == scope["scope_id"]
        ]

        if not scope_limits.empty:
            print(
                f"\nScope: {scope['scope_id']}"
            )
            print(scope_limits.to_string(index=False))

conn.close()
limit_conn.close()

print("\nINSPECTION COMPLETED")