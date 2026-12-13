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


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

requests = pd.read_csv(DATASET / "marketing_requests.csv")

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


# --------------------------------------------------
# TEST CASES
# --------------------------------------------------

test_cases = [
    "case_82",
    "case_143",
    "case_207",
    "case_333",
    "case_515"
]


print("=" * 90)
print("FIVE-CASE PERFORMANCE COMPARISON")
print("=" * 90)


for case_id in test_cases:

    request = requests[
        requests["case_id"] == case_id
    ].iloc[0]

    result = analyze_case(
        request,
        scopes,
        deliveries,
        outcomes,
        secondary
    )

    print("\n" + "=" * 90)
    print("CASE:", case_id)
    print("=" * 90)

    print("Objective:", result.get("objective"))
    print("Budget:", result.get("budget_usd"))
    print("Historical Spend:", result.get("total_spend_usd"))
    print(
        "Confirmed Outcomes:",
        result.get("confirmed_outcomes_observed")
    )

    print("\nAD VARIANT PERFORMANCE")
    print("-" * 90)

    if not result["deliveries"]:
        print("No historical deliveries found.")
        continue

    performance = pd.DataFrame(result["deliveries"])

    for ad_id, group in performance.groupby("ad_id"):

        total_spend = group["spend_usd"].sum()

        confirmed_rows = group[
            group["primary_outcome"].apply(
                lambda x: (
                    x["status"] == "confirmed"
                    and x["value"] is not None
                )
            )
        ]

        confirmed_outcomes = sum(
            row["value"]
            for row in confirmed_rows["primary_outcome"]
        )

        aggregate_cpo = (
            round(total_spend / confirmed_outcomes, 4)
            if confirmed_outcomes > 0
            else None
        )

        secondary_passes = sum(
            value is True
            for value in group["secondary_meets_limit"]
        )

        secondary_failures = sum(
            value is False
            for value in group["secondary_meets_limit"]
        )

        secondary_unknown = sum(
            value is None
            for value in group["secondary_meets_limit"]
        )

        print(f"\nAD: {ad_id}")
        print("Delivery Count:", len(group))
        print("Historical Spend:", round(total_spend, 2))
        print("Confirmed Outcomes:", confirmed_outcomes)
        print("Aggregate Cost per Outcome:", aggregate_cpo)

        print("Secondary Passes:", secondary_passes)
        print("Secondary Failures:", secondary_failures)
        print("Secondary Unknown:", secondary_unknown)

        print("\nIndividual Deliveries:")

        for _, delivery in group.iterrows():

            print({
                "delivery_id": delivery["delivery_id"],
                "scope_id": delivery["scope_id"],
                "spend": delivery["spend_usd"],
                "primary_status": delivery["primary_outcome"]["status"],
                "primary_value": delivery["primary_outcome"]["value"],
                "cost_per_outcome": delivery["cost_per_outcome_usd"],
                "secondary_status": delivery["secondary_metric"]["status"],
                "secondary_value": delivery["secondary_metric"]["value"],
                "secondary_pass": delivery["secondary_meets_limit"]
            })


print("\n" + "=" * 90)
print("FIVE-CASE ANALYSIS COMPLETED")
print("=" * 90)