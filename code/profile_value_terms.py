import pandas as pd
import re

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

requests = pd.read_csv(
    ROOT / "dataset" / "marketing_requests.csv"
)

print("=" * 75)
print("OUTCOME VALUE PROFILE")
print("=" * 75)

print("\nObjective distribution:")
print(requests["objective"].value_counts())

print("\nMissing outcome_value_usd:")
print(requests["outcome_value_usd"].isna().sum())

print("\nMissing incentive_cost_usd:")
print(requests["incentive_cost_usd"].isna().sum())

print("\nQuestions containing dollar amounts:")

count = 0

for _, row in requests.iterrows():

    question = str(row["question"])

    amounts = re.findall(
        r"\$\s*\d+(?:\.\d+)?",
        question
    )

    if amounts:

        count += 1

        print("\nCase:", row["case_id"])
        print("Objective:", row["objective"])
        print("Amounts:", amounts)
        print("Question:", question)

print("\nTotal requests containing dollar amounts:", count)