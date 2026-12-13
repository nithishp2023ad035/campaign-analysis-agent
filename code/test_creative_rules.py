"""Regression tests: run with `python -m pytest code/test_creative_rules.py`."""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))

import main as pipeline  # noqa: E402
from agent.creative_rules import is_spend_cap_only, match_creative_rule  # noqa: E402
from agent.reviewed_evidence import evaluate_reviewed_requirement  # noqa: E402

DATA = pipeline.load_inputs()
SAMPLES = pd.read_csv(ROOT / "dataset" / "sample_marketing_requests.csv")
GOLD = pd.read_csv(ROOT / "dataset" / "sample_output.csv").set_index("case_id")


def run(case_id, requests=None):
    requests = DATA["requests"] if requests is None else requests
    request = requests[requests.case_id == case_id].iloc[0]
    return pipeline.process_case(request, DATA["tables"])


def funded(allocations):
    return sorted(
        (a["ad_variant_id"], a["scope"]["scope_id"], float(a["allocation_usd"]))
        for a in allocations
    )


@pytest.mark.parametrize("case_id", list(SAMPLES.case_id))
def test_sample_allocation(case_id):
    result = run(case_id, SAMPLES)
    assert funded(result["allocation"]["allocations"]) == funded(
        json.loads(GOLD.loc[case_id].allocations_json)
    )


@pytest.mark.parametrize("case_id, ad_id, status", [
    ("case_71", "ad_201", "eligible"),
    ("case_71", "ad_200", "insufficient_evidence"),
    ("case_192", "ad_201", "insufficient_evidence"),
    ("case_192", "ad_200", "insufficient_evidence"),
    ("case_249", "ad_192", "eligible"),
    ("case_249", "ad_193", "ineligible"),
    ("case_394", "ad_192", "ineligible"),
    ("case_394", "ad_193", "ineligible"),
])
def test_regression_status(case_id, ad_id, status):
    results = run(case_id)["creative"]["eligibility_results"]
    assert {r["eligibility_status"] for r in results if r["ad_id"] == ad_id} == {status}


def test_spend_cap_is_not_a_creative_rule():
    text = "The available stock supports only $25 of additional spend for this version."
    assert is_spend_cap_only(text)
    assert match_creative_rule(text) is None


def test_unknown_wording_stays_blocked():
    assert not is_spend_cap_only("Artwork must include a blue banner.")


def test_every_active_rule_is_recognised():
    for reason in DATA["tables"]["limits"].query("max_spend_usd > 0").reason:
        if reason.startswith("Signed trafficking handoff"):
            assert match_creative_rule(reason), reason


@pytest.mark.parametrize("rule, media, window, status", [
    ("quick_share_label", "x/fold8-quick-share-2640137879781161.mp4", (7800, 12000), "eligible"),
    ("quick_share_label", "x/fold8-quick-share-2640137879781161.mp4", (0, 5200), "ineligible"),
    ("unpriced_same_phones", "x/bring-your-phone-video-1001434886017838.mp4", (1700, 5400), "eligible"),
    ("unpriced_same_phones", "x/bring-your-phone-video-1001434886017838.mp4", (7200, 11600), "ineligible"),
    ("shift_schedule_result", "x/tools-that-fit-15s-2671352843267916.mp4", None, "insufficient_evidence"),
])
def test_played_window(rule, media, window, status):
    assert evaluate_reviewed_requirement(rule, media, "", "", window)[0] == status
