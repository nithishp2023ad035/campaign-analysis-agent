import pandas as pd

from agent.shared_cap_resolver import extract_shared_cap_ad_ids

requests = pd.read_csv("dataset/marketing_requests.csv")

test_cases = [
    "case_82",
    "case_143",
    "case_207",
    "case_333",
    "case_515",
    "case_581"
]

print("=" * 75)
print("SHARED CAP AD ID EXTRACTION TEST")
print("=" * 75)

for case_id in test_cases:

    row = requests[requests["case_id"] == case_id]

    if row.empty:
        print(f"\n{case_id}: NOT FOUND")
        continue

    question = row.iloc[0]["question"]

    result = extract_shared_cap_ad_ids(question)

    print(f"\nCASE: {case_id}")
    print("RESULT:", result)

print("\nTESTS COMPLETED")