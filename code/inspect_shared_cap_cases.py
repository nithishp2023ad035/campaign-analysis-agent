
import sqlite3
import pandas as pd

REQUESTS_PATH = "dataset/marketing_requests.csv"
DB_PATH = "dataset/ad_limits.sqlite"
SCOPES_DB = "dataset/case_scopes.sqlite"

requests = pd.read_csv(REQUESTS_PATH)

conn = sqlite3.connect(DB_PATH)
limits = pd.read_sql_query("SELECT * FROM ad_limits", conn)
conn.close()

conn = sqlite3.connect(SCOPES_DB)
scopes = pd.read_sql_query("SELECT * FROM case_scopes", conn)
conn.close()

keywords = [
    "shared cap",
    "shared ceiling",
    "combined cap",
    "combined limit",
    "across both",
    "both variants",
    "together",
    "cannot exceed",
    "joint cap"
]

pattern = "|".join(keywords)

matches = requests[
    requests["question"].str.contains(
        pattern,
        case=False,
        na=False,
        regex=True
    )
]

print("=" * 80)
print("SHARED-CAP REQUEST ANALYSIS")
print("=" * 80)

print("Matching requests:", len(matches))

for _, request in matches.head(20).iterrows():

    case_id = request["case_id"]

    print("\n" + "=" * 80)
    print("CASE:", case_id)
    print("BUDGET:", request["budget_usd"])
    print("QUESTION:")
    print(request["question"])

    case_scopes = scopes[
        scopes["case_id"] == case_id
    ]

    scope_ids = case_scopes["scope_id"].tolist()

    print("\nELIGIBLE SCOPES:")
    print(
        case_scopes[
            ["scope_id", "eligible", "max_spend_usd"]
        ].to_string(index=False)
    )

    relevant_limits = limits[
        limits["scope_id"].isin(scope_ids)
    ]

    print("\nLIMIT RECORDS:")
    print(
        relevant_limits[
            [
                "limit_id",
                "scope_id",
                "ad_id",
                "max_spend_usd",
                "remaining_capacity",
                "effective_on",
                "reported_on",
                "reason"
            ]
        ].to_string(index=False)
    )

print("\nANALYSIS COMPLETED")
