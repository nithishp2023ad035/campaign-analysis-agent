import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

CSV_PATH = BASE_DIR / "dataset" / "marketing_requests.csv"

df = pd.read_csv(CSV_PATH)

print("=" * 65)
print("MARKETING REQUEST ANALYSIS")
print("=" * 65)

# 1. Objective distribution

print("\n1. OBJECTIVE DISTRIBUTION")

print(
    df["objective"]
    .value_counts(dropna=False)
    .to_string()
)

# 2. Secondary metric distribution

print("\n2. SECONDARY METRIC DISTRIBUTION")

print(
    df["secondary_metric"]
    .value_counts()
    .to_string()
)

# 3. Secondary operators

print("\n3. SECONDARY OPERATORS")

print(df["secondary_operator"].value_counts())

# 4. Campaign distribution

print("\n4. REQUESTS PER CAMPAIGN")

print(
    df["campaign_id"]
    .value_counts()
    .sort_index()
    .to_string()
)

# 5. Budget statistics

print("\n5. BUDGET STATISTICS")

print(df["budget_usd"].describe())

# 6. Date ranges

print("\n6. DATE RANGES")

for column in ["as_of", "decision_deadline"]:

    dates = pd.to_datetime(df[column])

    print(f"\n{column}")

    print("Earliest:", dates.min())
    print("Latest:", dates.max())

# 7. Success events

print("\n7. SUCCESS EVENTS")

print(
    df["success_event"]
    .value_counts()
    .to_string()
)

# 8. Missing values

print("\n8. MISSING VALUES")

print(
    df.isnull()
    .sum()
    .to_string()
)

# 9. Sample complex requests

print("\n9. COMPLEX REQUEST EXAMPLES")

for _, row in df.head(10).iterrows():

    print("\nCase:", row["case_id"])
    print("Campaign:", row["campaign_id"])
    print("Objective:", row["objective"])
    print("Success event:", row["success_event"])
    print("Secondary:", row["secondary_metric"])
    print("Limit:", row["secondary_operator"],
          row["secondary_limit_pct"])
    print("Budget:", row["budget_usd"])
    print("As of:", row["as_of"])

print("\nREQUEST PROFILING COMPLETED")