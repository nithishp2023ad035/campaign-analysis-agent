import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset"


def load_table(database, table):
    path = DATASET / database

    with sqlite3.connect(path) as conn:
        return pd.read_sql_query(
            f"SELECT * FROM {table}",
            conn
        )


outcomes = load_table(
    "outcome_reports.sqlite",
    "outcome_reports"
)

secondary = load_table(
    "secondary_reports.sqlite",
    "secondary_reports"
)

print("=" * 65)
print("REPORT TIMING AND CORRECTION ANALYSIS")
print("=" * 65)


# PRIMARY OUTCOME REPORTS
print("\n1. OUTCOME REPORT DATE STATISTICS")

print("Missing reported_on:")
print(outcomes["reported_on"].isna().sum())

print("Missing settles_on:")
print(outcomes["settles_on"].isna().sum())

print("\nOutcome reports with settlement dates:")

settled = outcomes[outcomes["settles_on"].notna()]

print(
    settled[
        [
            "report_id",
            "delivery_id",
            "event",
            "stage",
            "count",
            "reported_on",
            "settles_on",
            "measurement_definition"
        ]
    ].head(20).to_string(index=False)
)


# SECONDARY REPORTS
print("\n" + "=" * 65)
print("2. SECONDARY REPORT DATE STATISTICS")

print("Missing numerator:")
print(secondary["numerator"].isna().sum())

print("Missing denominator:")
print(secondary["denominator"].isna().sum())

print("Missing reported_on:")
print(secondary["reported_on"].isna().sum())

print("Missing settles_on:")
print(secondary["settles_on"].isna().sum())


print("\n3. SECONDARY REPORTS WITH SETTLEMENT DATES")

settled_secondary = secondary[
    secondary["settles_on"].notna()
]

print(
    settled_secondary.head(25).to_string(index=False)
)


print("\n4. REPORTS WITH MISSING NUMERATORS")

missing = secondary[
    secondary["numerator"].isna()
]

print(
    missing.head(20).to_string(index=False)
)


print("\n5. SECONDARY METRIC DUPLICATE REPORTS")

duplicates = secondary[
    secondary.duplicated(
        subset=["delivery_id", "metric"],
        keep=False
    )
].sort_values(["delivery_id", "metric", "reported_on"])

print(
    duplicates.head(40).to_string(index=False)
)


print("\n6. OUTCOME DUPLICATE REPORTS")

outcome_duplicates = outcomes[
    outcomes.duplicated(
        subset=["delivery_id", "event"],
        keep=False
    )
].sort_values(["delivery_id", "event", "reported_on"])

print(
    outcome_duplicates.head(40).to_string(index=False)
)


print("\nREPORT TIMING ANALYSIS COMPLETED")