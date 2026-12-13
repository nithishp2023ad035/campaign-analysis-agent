import sqlite3
import pandas as pd
from pathlib import Path

from agent.performance_analyzer import analyze_case
from agent.allocation_engine import allocate_budget

DATASET = Path("dataset")


def load_db(filename, table):
    conn = sqlite3.connect(DATASET / filename)
    df = pd.read_sql_query(f"SELECT * FROM {table}", conn)
    conn.close()
    return df


requests = pd.read_csv(
    DATASET / "sample_marketing_requests.csv"
)

scopes = load_db("case_scopes.sqlite", "case_scopes")
deliveries = load_db("delivery_report.sqlite", "delivery_report")
outcomes = load_db("outcome_reports.sqlite", "outcome_reports")
secondary = load_db("secondary_reports.sqlite", "secondary_reports")
limits = load_db("ad_limits.sqlite", "ad_limits")

sample_cases = [
    "case_01",
    "case_02",
    "case_03",
    "case_12",
    "case_13",
    "case_16",
    "case_27"
]

for case_id in sample_cases:

    matching = requests[requests["case_id"] == case_id]

    if matching.empty:
        print("CASE NOT FOUND:", case_id)
        continue

    request = matching.iloc[0]

    performance = analyze_case(
        request, scopes, deliveries, outcomes, secondary
    )

    result = allocate_budget(
        request, performance, scopes, limits
    )

    print("\n" + "=" * 65)
    print("CASE:", case_id)
    print("OBJECTIVE:", request["objective"])
    print("BUDGET:", request["budget_usd"])
    print("-" * 65)

    print("ALLOCATIONS:")
    for allocation in result["allocations"]:
        print(allocation)

    print("UNALLOCATED:", result["unallocated_budget_usd"])

    print("\nQUALIFIED CANDIDATES:")
    for candidate in result["qualified_candidates"]:
        print({
            "ad": candidate["ad_id"],
            "scope": candidate["scope_id"],
            "outcomes": candidate["qualifying_outcomes"],
            "cpo": candidate["cost_per_outcome_usd"],
            "secondary": candidate["secondary_value"],
            "secondary_pass": candidate["secondary_meets_limit"],
            "score": candidate["ranking_score"],
            "ad_limit": candidate["ad_limit"]["status"]
        })

