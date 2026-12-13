import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dataset"


def load_db(database, table):
    with sqlite3.connect(DATASET / database) as conn:
        return pd.read_sql_query(
            f"SELECT * FROM {table}",
            conn
        )


outcomes = load_db(
    "outcome_reports.sqlite",
    "outcome_reports"
)

secondary = load_db(
    "secondary_reports.sqlite",
    "secondary_reports"
)

print("=" * 70)
print("REPORT DEFINITION CLASSIFICATION")
print("=" * 70)


print("\n1. PRIMARY OUTCOME DEFINITIONS")

definitions = (
    outcomes["measurement_definition"]
    .fillna("NO_DEFINITION")
    .value_counts()
)

for definition, count in definitions.items():
    print(f"\nCount: {count}")
    print("Definition:", definition)


print("\n" + "=" * 70)
print("2. PRIMARY DUPLICATE GROUP SUMMARY")
print("=" * 70)

groups = outcomes.groupby(
    ["delivery_id", "event"],
    dropna=False
)

duplicate_groups = []

for (delivery_id, event), group in groups:
    if len(group) > 1:
        duplicate_groups.append({
            "delivery_id": delivery_id,
            "event": event,
            "records": len(group),
            "stages": ", ".join(
                group["stage"].dropna().astype(str).unique()
            ),
            "definitions": " | ".join(
                group["measurement_definition"]
                .dropna()
                .astype(str)
                .unique()
            )
        })

duplicate_df = pd.DataFrame(duplicate_groups)

print("Duplicate groups:", len(duplicate_df))

if not duplicate_df.empty:
    print(duplicate_df.head(30).to_string(index=False))


print("\n" + "=" * 70)
print("3. SECONDARY REPORT DEFINITIONS")
print("=" * 70)

print(
    "Total secondary records:",
    len(secondary)
)

print(
    "Duplicate delivery/metric groups:",
    secondary.duplicated(
        ["delivery_id", "metric"],
        keep=False
    ).sum()
)


print("\n4. SECONDARY RATE VALIDATION")

valid = secondary[
    secondary["numerator"].notna()
    & secondary["denominator"].notna()
    & (secondary["denominator"] > 0)
].copy()

valid["calculated_rate_pct"] = (
    valid["numerator"] / valid["denominator"] * 100
)

print("Valid numeric records:", len(valid))

print(
    "Rates above 100%:",
    (valid["calculated_rate_pct"] > 100).sum()
)

print(
    "Negative rates:",
    (valid["calculated_rate_pct"] < 0).sum()
)

print("\nExamples of rates above 100%:")

print(
    valid[valid["calculated_rate_pct"] > 100]
    .head(15)
    .to_string(index=False)
)


print("\nREPORT DEFINITION PROFILING COMPLETED")