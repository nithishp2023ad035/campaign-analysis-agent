import sqlite3
import pandas as pd

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset"


def load_db(filename, query):

    conn = sqlite3.connect(DATASET / filename)
    df = pd.read_sql_query(query, conn)
    conn.close()

    return df


# Load request
requests = pd.read_csv(
    DATASET / "marketing_requests.csv"
)

request = requests[
    requests["case_id"] == "case_36"
].iloc[0]

# Load eligible scopes
scopes = load_db(
    "case_scopes.sqlite",
    "SELECT * FROM case_scopes"
)

case_scopes = scopes[
    (scopes["case_id"] == "case_36") &
    (scopes["eligible"] == 1)
]

scope_ids = case_scopes["scope_id"].tolist()

# Load ad limits
limits = load_db(
    "ad_limits.sqlite",
    "SELECT * FROM ad_limits"
)

case_limits = limits[
    limits["scope_id"].isin(scope_ids)
]

# Load ads
ads = load_db(
    "ads.sqlite",
    "SELECT * FROM ads"
)

case_ads = ads[
    ads["campaign_id"] == request["campaign_id"]
]

print("=" * 75)
print("CASE 36 CONSTRAINT INSPECTION")
print("=" * 75)

print("\nREQUEST BUDGET:")
print(request["budget_usd"])

print("\nSCOPE MAXIMUM SPEND:")
print(case_scopes[["scope_id", "max_spend_usd"]])

print("\nAD LIMITS:")
print(case_limits.to_string(index=False))

print("\nCAMPAIGN ADS:")
print(
    case_ads[
        ["ad_id", "campaign_id", "ad_copy", "cta", "ad_source"]
    ].to_string(index=False)
)