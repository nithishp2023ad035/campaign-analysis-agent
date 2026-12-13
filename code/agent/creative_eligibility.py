import pandas as pd

from agent.limit_resolver import resolve_ad_limit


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

    text = str(reason).lower()

    if (
        "maximum 4-second video slot" in text
        and "order-ahead message" in text
    ):
        return "order_ahead_within_4_seconds"

    if "working pickup-time selector" in text:
        return "working_pickup_time_selector"

    if (
        "onboarding slot" in text
        and "automation setup dialog" in text
        and "trigger fields" in text
    ):
        return "setup_dialog_with_trigger_fields"

    if (
        "output-verification slot" in text
        and "generated draft" in text
        and "highlights section visible" in text
    ):
        return "generated_draft_with_highlights"

    if (
        "training-story slot" in text
        and "forward-facing outdoor running footage" in text
    ):
        return "jbl_training_story"

    if (
        "fit placement" in text
        and "side-on view" in text
        and "blue open-ear clip" in text
    ):
        return "jbl_fit_placement"

    return None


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

    if required == "working_pickup_time_selector":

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