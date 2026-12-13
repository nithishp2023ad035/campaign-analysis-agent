import sqlite3
import pandas as pd

from pathlib import Path

from agent.performance_analyzer import analyze_case


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset"


def load_database(filename, query):

    conn = sqlite3.connect(DATASET / filename)

    df = pd.read_sql_query(query, conn)

    conn.close()

    return df


# Load request data
requests = pd.read_csv(
    DATASET / "marketing_requests.csv"
)

# Load databases
scopes = load_database(
    "case_scopes.sqlite",
    "SELECT * FROM case_scopes"
)

deliveries = load_database(
    "delivery_report.sqlite",
    "SELECT * FROM delivery_report"
)

outcomes = load_database(
    "outcome_reports.sqlite",
    "SELECT * FROM outcome_reports"
)

secondary = load_database(
    "secondary_reports.sqlite",
    "SELECT * FROM secondary_reports"
)


# Test one request
request = requests.iloc[0]

result = analyze_case(
    request,
    scopes,
    deliveries,
    outcomes,
    secondary
)


print("=" * 75)
print("PERFORMANCE ANALYZER TEST")
print("=" * 75)

print("Case ID:", result["case_id"])
print("Status:", result["status"])
print("Objective:", result.get("objective"))
print("Total Spend:", result.get("total_spend_usd"))
print("Contribution Terms:", result.get("contribution_terms"))

print(
    "Total Gross Contribution:",
    result.get("total_gross_contribution_usd")
)

print(
    "Total Historical Net Value:",
    result.get("total_historical_net_value_usd")
)

print("\nDELIVERY ANALYSIS")
print("-" * 75)

for delivery in result["deliveries"]:

    print("\nDelivery:", delivery["delivery_id"])
    print("Ad:", delivery["ad_id"])
    print("Spend:", delivery["spend_usd"])

    print(
        "Primary Outcome:",
        delivery["primary_outcome"]
    )

    print(
        "Cost per Outcome:",
        delivery["cost_per_outcome_usd"]
    )
    print(
        "Contribution Per Unit:",
        delivery.get("contribution_per_unit_usd")
    )

    print(
        "Gross Contribution:",
        delivery.get("gross_contribution_usd")
    )

    print(
        "Historical Net Value:",
        delivery.get("historical_net_value_usd")
    )

    print(
        "Secondary Metric:",
        delivery["secondary_metric"]
    )

    print(
        "Meets Secondary Limit:",
        delivery["secondary_meets_limit"]
    )
    print(
        "Net Contribution Per Unit:",
        delivery.get("net_contribution_per_unit_usd")
    )

    print(
        "Net Contribution Per Dollar:",
        delivery.get("net_contribution_per_dollar")
    )

print("\n" + "=" * 75)
print("CASE 36 VALIDATION")
print("=" * 75)

print("\nREQUEST DETAILS:")
print(request.to_dict())

print("\nELIGIBLE SCOPES:")

case_scopes = scopes[
    (scopes["case_id"] == request["case_id"]) &
    (scopes["eligible"] == 1)
]

print(case_scopes.to_string(index=False))

print("\nDELIVERY DETAILS:")

scope_ids = case_scopes["scope_id"].tolist()

case_deliveries = deliveries[
    deliveries["scope_id"].isin(scope_ids)
]

print(
    case_deliveries[
        [
            "delivery_id",
            "scope_id",
            "ad_id",
            "delivery_date",
            "spend_usd"
        ]
    ].to_string(index=False)
)
print("\nTOTAL HISTORICAL SPEND:")
print(case_deliveries["spend_usd"].sum())