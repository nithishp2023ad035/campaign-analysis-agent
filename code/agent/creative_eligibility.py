import pandas as pd

from agent.creative_rules import is_spend_cap_only, match_creative_rule
from agent.limit_resolver import resolve_ad_limit
from agent.reviewed_evidence import evaluate_reviewed_requirement


# ---------------------------------------------------------
# MANUALLY REVIEWED VISUAL EVIDENCE
# ---------------------------------------------------------

MANUAL_VISUAL_EVIDENCE = {

    "media/starbucks/scheduled-pickup-1094349916323568.mp4": {
        "order_ahead_visible_ms": 3000,
        "order_ahead_text": "Order ahead in the app",

        "pickup_selector_working": False,

        "pickup_selector_observation": (
            "Pickup-time options are displayed and 11:10-11:15 "
            "is highlighted, but no user selection or field update "
            "is demonstrated."
        ),

        "evidence_source": "manual_visual_review",
        "verified": True
    }
}


# ---------------------------------------------------------
# JBL SCOPE-SPECIFIC VISUAL EVIDENCE
# ---------------------------------------------------------

JBL_SCOPE_EVIDENCE = {

    ("ad_201", "scope_1094"): {
        "eligibility_status": "eligible",
        "evidence_source": "manual_visual_review",
        "verified": True,

        "reason": (
            "Forward-facing outdoor running footage is visible "
            "in the reviewed delivery excerpt."
        )
    },

    ("ad_201", "scope_1161"): {
        "eligibility_status": "insufficient_evidence",
        "evidence_source": "manual_visual_review",
        "verified": False,

        "reason": (
            "The blue open-ear clip is visible from the side, "
            "but the available excerpt does not establish that "
            "the wearer is moving while the clip remains visible. "
            "Further visual evidence is required."
        )
    }
}


# ---------------------------------------------------------
# IDENTIFY REQUIRED CREATIVE SCREEN
# ---------------------------------------------------------

def identify_required_screen(reason):
    """
    Identify the required creative treatment from a signed limit.
    """

    return match_creative_rule(reason)


# ---------------------------------------------------------
# GET PLAYED VIDEO DURATION
# ---------------------------------------------------------

def get_delivery_duration(
    video_segments,
    delivery_id,
    as_of
):
    """
    Calculate played duration from date-eligible segment records.

    Reject incomplete or discontinuous segment coverage.
    """

    if video_segments is None or video_segments.empty:
        return None

    segments = video_segments[
        video_segments["delivery_id"] == delivery_id
    ].copy()

    if segments.empty:
        return None

    segments["reported_on"] = pd.to_datetime(
        segments["reported_on"],
        errors="coerce"
    )

    cutoff = pd.Timestamp(as_of)

    segments = segments[
        segments["reported_on"] <= cutoff
    ].copy()

    if segments.empty:
        return None

    segments["segment_start_ms"] = pd.to_numeric(
        segments["segment_start_ms"],
        errors="coerce"
    )

    segments["segment_end_ms"] = pd.to_numeric(
        segments["segment_end_ms"],
        errors="coerce"
    )

    segments = segments.dropna(
        subset=[
            "segment_start_ms",
            "segment_end_ms"
        ]
    )

    segments = segments.sort_values(
        "segment_start_ms"
    )

    if segments.empty:
        return None

    intervals = []

    for _, row in segments.iterrows():

        start = int(row["segment_start_ms"])
        end = int(row["segment_end_ms"])

        if start < 0 or end <= start:
            return None

        intervals.append((start, end))

    # Require coverage from zero with no gaps or overlaps.
    expected_end = 0

    for start, end in intervals:

        if start != expected_end:
            return None

        expected_end = end

    return expected_end


def get_delivery_window(video_segments, delivery_id, as_of):
    """
    Return (start_ms, end_ms) of the source footage that played,
    or None when segment records are missing or not contiguous.
    """

    if video_segments is None or video_segments.empty:
        return None

    rows = video_segments[video_segments["delivery_id"] == delivery_id]
    rows = rows[
        pd.to_datetime(rows["reported_on"], errors="coerce")
        <= pd.Timestamp(as_of)
    ].sort_values("segment_start_ms")

    if rows.empty:
        return None

    intervals = list(zip(rows["segment_start_ms"], rows["segment_end_ms"]))

    if any(end <= start or start < 0 for start, end in intervals):
        return None

    if any(a[1] != b[0] for a, b in zip(intervals, intervals[1:])):
        return None

    return int(intervals[0][0]), int(intervals[-1][1])


# ---------------------------------------------------------
# EVALUATE ONE DELIVERY'S CREATIVE ELIGIBILITY
# ---------------------------------------------------------

def evaluate_delivery_creative_eligibility(
    limits,
    scope_id,
    ad_id,
    delivery_id,
    as_of,
    video_segments,
    ads
):
    """
    Evaluate one delivered creative against its applicable
    signed restriction and playback evidence.
    """

    limit = resolve_ad_limit(
        limits,
        scope_id,
        ad_id,
        as_of
    )

    result = {
        "scope_id": scope_id,
        "ad_id": ad_id,
        "delivery_id": delivery_id,

        "limit_id": limit.get("limit_id"),
        "limit_status": limit["status"],

        "required_screen": None,
        "played_duration_ms": None,

        "eligibility_status": "insufficient_evidence",

        "evidence_source": None,
        "reason": None
    }

    # -----------------------------------------------------
    # NO ACTIVE AD-SPECIFIC RESTRICTION
    # -----------------------------------------------------

    if limit["status"] in (
        "no_explicit_limit",
        "not_yet_effective"
    ):

        result["eligibility_status"] = "unrestricted"

        result["reason"] = (
            "No active ad-specific creative restriction applies "
            "as of the decision date."
        )

        return result

    # -----------------------------------------------------
    # BLOCKED LIMIT
    # -----------------------------------------------------

    if limit["status"] == "blocked":

        result["eligibility_status"] = "ineligible"

        result["reason"] = (
            "The applicable ad-specific limit is blocked."
        )

        return result

    # -----------------------------------------------------
    # UNKNOWN LIMIT STATUS
    # -----------------------------------------------------

    if limit["status"] != "approved":

        result["eligibility_status"] = "insufficient_evidence"

        result["reason"] = (
            "The ad-limit status could not be established."
        )

        return result

    # -----------------------------------------------------
    # IDENTIFY CREATIVE REQUIREMENT
    # -----------------------------------------------------

    required = identify_required_screen(
        limit.get("reason", "")
    )

    result["required_screen"] = required

    if required is None and is_spend_cap_only(limit.get("reason", "")):

        result["eligibility_status"] = "unrestricted"

        result["reason"] = (
            "The active ad limit caps spend only; it places no "
            "condition on the creative."
        )

        return result

    if required is None:

        result["eligibility_status"] = (
            "requirement_not_recognized"
        )

        result["reason"] = (
            "The active creative restriction is not recognized. "
            "Manual review is required."
        )

        return result

    # -----------------------------------------------------
    # CHECK AD METADATA
    # -----------------------------------------------------

    if ads is None or ads.empty:

        result["reason"] = "Ad metadata unavailable."

        return result

    ad_rows = ads[
        ads["ad_id"] == ad_id
    ]

    if ad_rows.empty:

        result["reason"] = "Ad metadata unavailable."

        return result

    media_path = str(
        ad_rows.iloc[0]["media_path"]
    )

    # -----------------------------------------------------
    # JBL SCOPE-SPECIFIC CREATIVE REQUIREMENTS
    # -----------------------------------------------------

    if required in (
        "jbl_training_story",
        "jbl_fit_placement"
    ):

        jbl_evidence = JBL_SCOPE_EVIDENCE.get(
            (ad_id, scope_id)
        )

        if not jbl_evidence:

            result["eligibility_status"] = (
                "insufficient_evidence"
            )

            result["reason"] = (
                "No verified scope-specific JBL visual evidence "
                "is available."
            )

            return result

        result["evidence_source"] = (
            jbl_evidence["evidence_source"]
        )

        result["eligibility_status"] = (
            jbl_evidence["eligibility_status"]
        )

        result["reason"] = jbl_evidence["reason"]

        return result

    # -----------------------------------------------------
    # OTHER CREATIVE REQUIREMENTS
    # -----------------------------------------------------

    reviewed = evaluate_reviewed_requirement(
        required,
        media_path,
        ad_rows.iloc[0]["ad_copy"],
        ad_rows.iloc[0]["cta"],
        get_delivery_window(video_segments, delivery_id, as_of)
    )

    if reviewed:

        (
            result["eligibility_status"],
            result["reason"],
            result["evidence_source"]
        ) = reviewed

        result["played_duration_ms"] = get_delivery_duration(
            video_segments,
            delivery_id,
            as_of
        )

        return result

    visual = MANUAL_VISUAL_EVIDENCE.get(
        media_path
    )

    if (
        not visual
        or visual.get("verified") is not True
    ):

        result["reason"] = (
            "No independently reviewed visual evidence available."
        )

        return result

    result["evidence_source"] = (
        visual["evidence_source"]
    )

    # -----------------------------------------------------
    # GET ACTUAL PLAYED DURATION
    # -----------------------------------------------------

    duration = get_delivery_duration(
        video_segments,
        delivery_id,
        as_of
    )

    result["played_duration_ms"] = duration

    if duration is None:

        result["reason"] = (
            "Playback duration could not be established."
        )

        return result

    # -----------------------------------------------------
    # STARBUCKS REQUIREMENT 1:
    # ORDER-AHEAD MESSAGE WITHIN FOUR SECONDS
    # -----------------------------------------------------

    if required == "order_ahead_within_4_seconds":

        message_time = visual.get(
            "order_ahead_visible_ms"
        )

        # First check the maximum slot duration.
        if duration > 4000:

            result["eligibility_status"] = "ineligible"

            result["reason"] = (
                f"Played duration is {duration} ms, exceeding "
                "the maximum four-second slot duration."
            )

        # Then check whether the message appears in time.
        elif (
            message_time is None
            or message_time < 0
            or message_time >= duration
        ):

            result["eligibility_status"] = "ineligible"

            result["reason"] = (
                "The order-ahead message was not verified "
                "within the required four-second window."
            )

        else:

            result["eligibility_status"] = "eligible"

            result["reason"] = (
                f"Played duration is {duration} ms. "
                f"Order-ahead message is visible at "
                f"{message_time} ms."
            )

        return result

    # -----------------------------------------------------
    # STARBUCKS REQUIREMENT 2:
    # WORKING PICKUP-TIME SELECTOR
    # -----------------------------------------------------

    if required in (
        "working_pickup_time_selector",
        "working_pickup_time_choice"
    ):

        if visual.get("pickup_selector_working") is True:

            result["eligibility_status"] = "eligible"

            result["reason"] = (
                "A working pickup-time selector was demonstrated."
            )

        else:

            result["eligibility_status"] = "ineligible"

            result["reason"] = visual.get(
                "pickup_selector_observation",
                "Working selector functionality was not demonstrated."
            )

        return result

    # -----------------------------------------------------
    # OTHER RECOGNIZED REQUIREMENTS
    # -----------------------------------------------------

    result["eligibility_status"] = (
        "insufficient_evidence"
    )

    result["reason"] = (
        "This requirement needs its corresponding verified "
        "screen evidence."
    )

    return result