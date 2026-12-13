import sqlite3
import pandas as pd

from agent.creative_eligibility import (
    evaluate_creative_eligibility
)


db = sqlite3.connect("dataset/ad_limits.sqlite")
limits = pd.read_sql_query(
    "SELECT * FROM ad_limits",
    db
)
db.close()


# Visual evidence independently inspected from the video frames.
visual_evidence = [
    {
        "delivery_id": "delivery_2122",
        "segment_start_ms": 2700,
        "segment_end_ms": 6200,
        "observed_screen": "setup_dialog_with_trigger_fields",
        "verified": True,
        "evidence_source": "inspected_video_frames"
    },
    {
        "delivery_id": "delivery_2123",
        "segment_start_ms": 8700,
        "segment_end_ms": 11600,
        "observed_screen": "generated_draft_with_highlights",
        "verified": True,
        "evidence_source": "inspected_video_frames"
    },
    {
        "delivery_id": "delivery_2369",
        "segment_start_ms": 2700,
        "segment_end_ms": 6200,
        "observed_screen": "setup_dialog_with_trigger_fields",
        "verified": True,
        "evidence_source": "inspected_video_frames"
    },
    {
        "delivery_id": "delivery_2370",
        "segment_start_ms": 8700,
        "segment_end_ms": 11600,
        "observed_screen": "generated_draft_with_highlights",
        "verified": True,
        "evidence_source": "inspected_video_frames"
    }
]


tests = [
    {
        "case": "case_268",
        "scope": "scope_1196",
        "ad": "ad_202",
        "delivery": "delivery_2122",
        "expected": "eligible"
    },
    {
        "case": "case_268",
        "scope": "scope_1196",
        "ad": "ad_203",
        "delivery": "delivery_2123",
        "expected": "ineligible"
    },
    {
        "case": "case_627",
        "scope": "scope_1377",
        "ad": "ad_202",
        "delivery": "delivery_2369",
        "expected": "ineligible"
    },
    {
        "case": "case_627",
        "scope": "scope_1377",
        "ad": "ad_203",
        "delivery": "delivery_2370",
        "expected": "eligible"
    }
]


print("=" * 80)
print("CREATIVE ELIGIBILITY REGRESSION TESTS")
print("=" * 80)

all_passed = True

for test in tests:

    result = evaluate_creative_eligibility(
        limits=limits,
        scope_id=test["scope"],
        ad_id=test["ad"],
        delivery_id=test["delivery"],
        as_of="2026-11-13",
        visual_evidence=visual_evidence
    )

    passed = (
        result["eligibility_status"] == test["expected"]
    )

    all_passed = all_passed and passed

    print(
        f'{test["case"]} | '
        f'{test["ad"]} | '
        f'{result["required_screen"]} | '
        f'{result["eligibility_status"]} | '
        f'{"PASS" if passed else "FAIL"}'
    )

print("\nOVERALL:", "PASS" if all_passed else "FAIL")
