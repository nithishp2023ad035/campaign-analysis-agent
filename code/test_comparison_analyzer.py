import sqlite3
import pandas as pd

from pathlib import Path

from agent.performance_analyzer import analyze_case
from agent.creative_analyzer import analyze_creative_evidence
from agent.comparison_analyzer import analyze_comparisons


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset"


def load_database(filename, query):
    conn = sqlite3.connect(DATASET / filename)
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


requests = pd.read_csv(
    DATASET / "sample_marketing_requests.csv"
)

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

ab_tests = load_database(
    "ab_tests.sqlite",
    "SELECT * FROM ab_tests"
)

video_segments = load_database(
    "video_segment_metrics.sqlite",
    "SELECT * FROM video_segment_metrics"
)

ads = load_database(
    "ads.sqlite",
    "SELECT * FROM ads"
)


for case_id in ["case_01", "case_32"]:

    request = requests[
        requests["case_id"] == case_id
    ].iloc[0]

    # Get only this case's eligible scopes
    case_scopes = scopes[
        (scopes["case_id"] == request["case_id"]) &
        (scopes["eligible"] == 1)
    ]

    scope_ids = case_scopes["scope_id"].tolist()

    # Restrict deliveries to this case
    case_deliveries = deliveries[
        deliveries["scope_id"].isin(scope_ids)
    ].copy()

    # Keep only deliveries available by as_of
    case_deliveries["delivery_date"] = pd.to_datetime(
        case_deliveries["delivery_date"]
    )

    case_deliveries = case_deliveries[
        case_deliveries["delivery_date"] <= pd.Timestamp(request["as_of"])
    ]

    performance = analyze_case(
        request,
        scopes,
        deliveries,
        outcomes,
        secondary
    )

    creative = analyze_creative_evidence(
        request,
        case_deliveries,
        ab_tests,
        video_segments,
        ads
    )

    result = analyze_comparisons(
        creative,
        performance,
        request
    )

    print("\n" + "=" * 75)
    print("COMPARISON ANALYZER:", case_id)
    print("=" * 75)

    for comparison in result["completed_comparisons"]:

        print("\nComparison:", comparison["comparison_id"])
        print("Varied:", comparison["varied"])
        print("Held fixed:", comparison["held_fixed"])

        for arm in comparison["arms"]:

            print("\nArm:", arm["arm_id"])
            print("Ad:", arm["ad_variant_id"])
            print("Delivery:", arm["delivery_id"])
            print("Performance status:", arm["performance_status"])
            print("Finding:", arm.get("finding"))


print("\nCOMPARISON ANALYZER TEST COMPLETE")
