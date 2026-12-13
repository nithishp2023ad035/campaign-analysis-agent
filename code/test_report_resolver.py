import sqlite3
import pandas as pd

from pathlib import Path
from agent.report_resolver import (
    resolve_primary_outcome,
    resolve_secondary_metric
)

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset"


def load_database(filename, query):
    conn = sqlite3.connect(DATASET / filename)

    df = pd.read_sql_query(query, conn)

    conn.close()

    return df


outcomes = load_database(
    "outcome_reports.sqlite",
    "SELECT * FROM outcome_reports"
)

secondary = load_database(
    "secondary_reports.sqlite",
    "SELECT * FROM secondary_reports"
)


print("=" * 75)
print("PRIMARY OUTCOME RESOLVER TEST")
print("=" * 75)

tests = [
    (
        "delivery_1000",
        "verified_first_sandbox_campaign_published",
        "2026-08-27"
    ),
    (
        "delivery_1003",
        "fulfilled_featured_multipack_order",
        "2026-12-16"
    ),
    (
        "delivery_1005",
        "retained_order_with_featured_creme_bar",
        "2026-05-05"
    ),
    (
        "delivery_1019",
        "net_fulfilled_featured_apple_unit",
        "2026-12-18"
    ),
    (
        "delivery_1061",
        "confirmed_eligible_kit_request",
        "2026-01-29"
    )
]

for delivery_id, event, as_of in tests:

    result = resolve_primary_outcome(
        outcomes,
        delivery_id,
        event,
        as_of
    )

    print(delivery_id, result)


print("\n" + "=" * 75)
print("SECONDARY METRIC RESOLVER TEST")
print("=" * 75)

result = resolve_secondary_metric(
    secondary,
    "delivery_1108",
    "approved_poster_share_of_qr_entries",
    "2026-12-08"
)

print("December 8:", result)

result = resolve_secondary_metric(
    secondary,
    "delivery_1108",
    "approved_poster_share_of_qr_entries",
    "2026-12-10"
)

print("December 10:", result)

print("\n" + "=" * 75)
print("ADDITIONAL EDGE CASE TESTS")
print("=" * 75)

# --------------------------------------------------
# TEST 1: Primary outcome - delivery_1040
# Find the actual outcome event from the database
# --------------------------------------------------

matching_events = outcomes.loc[
    (outcomes["delivery_id"] == "delivery_1040") &
    (outcomes["stage"] == "outcome"),
    "event"
].dropna().unique()

print("\nDelivery 1040 events:", matching_events)

for event in matching_events:

    result = resolve_primary_outcome(
        outcomes,
        "delivery_1040",
        event,
        "2026-05-13"
    )

    print("delivery_1040:", event, result)


# --------------------------------------------------
# TEST 2: Secondary metric - delivery_533
# --------------------------------------------------

result = resolve_secondary_metric(
    secondary,
    "delivery_533",
    "late_gift_fulfillment_rate",
    "2026-12-20"
)

print("\ndelivery_533:", result)


# --------------------------------------------------
# TEST 3: Secondary metric - delivery_947
# --------------------------------------------------

result = resolve_secondary_metric(
    secondary,
    "delivery_947",
    "correct_practice_org_share_of_workflow_starts",
    "2026-11-13"
)

print("\ndelivery_947:", result)

print("\nALL TESTS COMPLETED")