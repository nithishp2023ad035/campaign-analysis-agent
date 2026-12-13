import sqlite3
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "dataset" / "marketing_data.sqlite"

# Find the actual database files.
DATASET = ROOT / "dataset"

print("=" * 65)
print("PRIMARY AND SECONDARY METRIC PROFILING")
print("=" * 65)

# Find database names.
for file in sorted(DATASET.glob("*.sqlite")):
    print("Database:", file.name)

# Inspect outcome reports.
outcome_db = DATASET / "outcome_reports.sqlite"

with sqlite3.connect(outcome_db) as conn:
    outcomes = pd.read_sql_query(
        "SELECT * FROM outcome_reports",
        conn
    )

print("\n1. OUTCOME REPORT STRUCTURE")
print(outcomes.columns.tolist())

print("\n2. OUTCOME EVENTS")
print(outcomes["event"].value_counts().to_string())

print("\n3. OUTCOME STAGES")
print(outcomes["stage"].value_counts(dropna=False).to_string())

print("\n4. MEASUREMENT DEFINITIONS")
print(
    outcomes["measurement_definition"]
    .value_counts(dropna=False)
    .head(30)
    .to_string()
)

print("\n5. OUTCOME REPORT EXAMPLES")
print(outcomes.head(10).to_string(index=False))


# Inspect secondary reports.
secondary_db = DATASET / "secondary_reports.sqlite"

with sqlite3.connect(secondary_db) as conn:
    secondary = pd.read_sql_query(
        "SELECT * FROM secondary_reports",
        conn
    )

print("\n" + "=" * 65)
print("6. SECONDARY REPORT STRUCTURE")
print("=" * 65)

print(secondary.columns.tolist())

print("\n7. SECONDARY METRIC COUNTS")
print(
    secondary["metric"]
    .value_counts()
    .to_string()
)

print("\n8. SECONDARY WINDOW DISTRIBUTION")
print(
    secondary["window_days"]
    .value_counts(dropna=False)
    .sort_index()
    .to_string()
)

print("\n9. SECONDARY REPORT EXAMPLES")
print(secondary.head(15).to_string(index=False))


# Inspect the output CSV header.
output_file = DATASET / "output.csv"

if output_file.exists():
    output = pd.read_csv(output_file, nrows=0)
    print("\n10. REQUIRED OUTPUT COLUMNS")
    print(output.columns.tolist())

print("\nMETRIC PROFILING COMPLETED")