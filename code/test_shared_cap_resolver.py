
import pandas as pd

from agent.shared_cap_resolver import resolve_shared_cap


requests = pd.read_csv("dataset/marketing_requests.csv")

test_cases = [
    "case_82",
    "case_143",
    "case_207",
    "case_333",
    "case_515"
]

print("=" * 75)
print("SHARED CAP RESOLVER TEST")
print("=" * 75)

for case_id in test_cases:

    request = requests[
        requests["case_id"] == case_id
    ].iloc[0]

    result = resolve_shared_cap(
        request["question"],
        request["as_of"]
    )

    print("\nCASE:", case_id)
    print("AS OF:", request["as_of"])
    print("RESULT:", result)


print("\nFUTURE-DATE TEST")

future_result = resolve_shared_cap(
    """
    The shared cap published and effective on
    2026-12-20 is $100.
    """,
    "2026-12-16"
)

print(future_result)

print("\nTESTS COMPLETED")
