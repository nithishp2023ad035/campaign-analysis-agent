import sys
sys.path.insert(0, "code")

from main import load_inputs
from agent.creative_eligibility import identify_required_screen

limits = load_inputs()["tables"]["limits"]

print("TOTAL LIMIT RECORDS:", len(limits))

for _, row in limits.iterrows():
    reason = str(row["reason"]).strip()

    if not reason:
        continue

    required = identify_required_screen(reason)

    print("\nLIMIT:", row["limit_id"])
    print("SCOPE:", row["scope_id"])
    print("AD:", row["ad_id"])
    print("REQUIREMENT:", required)
    print("REASON:", reason)
