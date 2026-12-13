import pandas as pd

from pathlib import Path

from agent.value_terms import resolve_contribution_terms


ROOT = Path(__file__).resolve().parents[1]

requests = pd.read_csv(
    ROOT / "dataset" / "marketing_requests.csv"
)

test_cases = [
    "case_36",
    "case_158",
    "case_296",
    "case_532",
    "case_569"
]

print("=" * 75)
print("CONTRIBUTION VALUE PARSER TEST")
print("=" * 75)

for case_id in test_cases:

    request = requests[
        requests["case_id"] == case_id
    ].iloc[0]

    result = resolve_contribution_terms(
        request["question"],
        request["as_of"]
    )

    print("\nCase:", case_id)
    print("Campaign:", request["campaign_id"])
    print("As of:", request["as_of"])
    print("Result:", result)

print("\n" + "=" * 75)
print("EDGE CASE TESTS")
print("=" * 75)

# Test 1: Contribution terms are not yet effective
future_question = (
    "Signed contribution terms published and effective on "
    "2026-12-20 are $22 per qualifying unit for ad_09 "
    "and $25 for ad_11."
)

future_result = resolve_contribution_terms(
    future_question,
    "2026-12-16"
)

print("\nFuture effective date:")
print(future_result)

assert future_result["status"] == "not_yet_effective"
assert future_result["contributions"] == {}

# Test 2: No contribution terms available
missing_result = resolve_contribution_terms(
    "Compare the campaign performance of both advertisements.",
    "2026-12-16"
)

print("\nMissing contribution terms:")
print(missing_result)

assert missing_result["status"] == "unavailable"

print("\nAll edge-case tests passed.")