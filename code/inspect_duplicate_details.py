import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset"

outcome_db = DATASET / "outcome_reports.sqlite"
secondary_db = DATASET / "secondary_reports.sqlite"
delivery_db = DATASET / "delivery_report.sqlite"
scope_db = DATASET / "case_scopes.sqlite"

# --------------------------------------------------
# 1. PRIMARY OUTCOME DUPLICATES
# --------------------------------------------------

conn = sqlite3.connect(outcome_db)

outcomes = pd.read_sql_query("""
    SELECT
        delivery_id,
        event,
        stage,
        count,
        reported_on,
        settles_on,
        measurement_definition
    FROM outcome_reports
    ORDER BY delivery_id, event, reported_on
""", conn)

conn.close()

duplicate_mask = outcomes.duplicated(
    subset=["delivery_id", "event"],
    keep=False
)

duplicates = outcomes[duplicate_mask].copy()

print("=" * 90)
print("PRIMARY OUTCOME DUPLICATES")
print("=" * 90)

print("Duplicate records:", len(duplicates))
print("Duplicate groups:",
      duplicates.groupby(["delivery_id", "event"]).ngroups)

print(duplicates.to_string(index=False))


# --------------------------------------------------
# 2. SECONDARY REPORT DUPLICATES
# --------------------------------------------------

conn = sqlite3.connect(secondary_db)

secondary = pd.read_sql_query("""
    SELECT
        delivery_id,
        metric,
        numerator,
        denominator,
        window_days,
        reported_on,
        settles_on
    FROM secondary_reports
    ORDER BY delivery_id, metric, reported_on
""", conn)

conn.close()

duplicate_mask = secondary.duplicated(
    subset=["delivery_id", "metric"],
    keep=False
)

secondary_duplicates = secondary[duplicate_mask].copy()

print("\n" + "=" * 90)
print("SECONDARY REPORT DUPLICATES")
print("=" * 90)

print("Duplicate records:", len(secondary_duplicates))
print("Duplicate groups:",
      secondary_duplicates.groupby(
          ["delivery_id", "metric"]
      ).ngroups)

print(secondary_duplicates.to_string(index=False))


# --------------------------------------------------
# 3. CONNECT REPORTS TO REQUEST CASES
# --------------------------------------------------

conn_delivery = sqlite3.connect(delivery_db)
conn_scope = sqlite3.connect(scope_db)

deliveries = pd.read_sql_query("""
    SELECT delivery_id, scope_id, ad_id, delivery_date, spend_usd
    FROM delivery_report
""", conn_delivery)

scopes = pd.read_sql_query("""
    SELECT scope_id, case_id, eligible
    FROM case_scopes
""", conn_scope)

conn_delivery.close()
conn_scope.close()

requests = pd.read_csv(DATASET / "marketing_requests.csv")

delivery_cases = deliveries.merge(
    scopes,
    on="scope_id",
    how="left"
)

delivery_cases = delivery_cases.merge(
    requests[["case_id", "as_of", "success_event"]],
    on="case_id",
    how="left"
)

print("\n" + "=" * 90)
print("REQUEST DATE AND OUTCOME EVENT EXAMPLES")
print("=" * 90)

examples = duplicates.merge(
    delivery_cases[
        ["delivery_id", "case_id", "as_of", "success_event"]
    ],
    on="delivery_id",
    how="left"
)

print(examples.head(50).to_string(index=False))

print("\nDUPLICATE INSPECTION COMPLETED")