"""
Apply reviewed visual observations and copy checks to a signed
creative requirement.
"""

import json
from pathlib import Path


_DATA = json.loads(
    (Path(__file__).with_name("visual_evidence.json"))
    .read_text(encoding="utf-8")
)

VIDEO_TYPES = (".mp4", ".mov", ".webm")


def media_key(media_path):
    """File stem; multi-image galleries get a '+gallery' suffix."""

    files = str(media_path).split()

    if not files or files[0].lower() in ("nan", "none"):
        return None

    stem = Path(files[0]).stem

    return stem + "+gallery" if len(files) > 1 else stem


def _check_copy(required, ad_copy, cta, key):
    """Requirements that the ad record itself settles."""

    if required in ("telugu_body_copy", "english_body_copy"):
        telugu = any("ఀ" <= c <= "౿" for c in ad_copy)
        meets = telugu if required == "telugu_body_copy" else not telugu
        language = "Telugu" if telugu else "English"

        return meets, f"The served body copy is in {language}."

    if required == "caption_only_pickup_promise":
        if key is not None:
            return False, (
                "This ad carries attached media; the slot takes "
                "a caption only."
            )

        meets = "pickup time" in ad_copy.lower() and cta == "Install Now"

        return meets, f"Text-only ad with CTA '{cta}': \"{ad_copy}\""

    if key is None and required == "working_pickup_time_choice":
        return False, (
            "Text-only ad; the slot needs the pickup-time choice "
            "shown in the video."
        )

    return None


def evaluate_reviewed_requirement(
    required,
    media_path,
    ad_copy,
    cta,
    window
):
    """
    Return (status, reason, evidence_source), or None when nothing
    has been reviewed for this requirement and creative.
    """

    key = media_key(media_path)

    checked = _check_copy(required, str(ad_copy), str(cta), key)

    if checked:
        meets, reason = checked

        return (
            "eligible" if meets else "ineligible",
            reason,
            "ad_record"
        )

    entry = _DATA["rules"].get(required, {}).get(key)

    if entry is None:
        return None

    source = _DATA["evidence_source"]
    reason = entry["observation"]

    if not entry["meets"]:
        return "ineligible", reason, source

    is_video = str(media_path).strip().lower().endswith(VIDEO_TYPES)

    if not is_video:
        return "eligible", reason, source

    if window is None:
        return (
            "insufficient_evidence",
            "The played window could not be established. " + reason,
            source
        )

    start, end = window
    played = f"Played {start}-{end} ms of the source video."
    shown_from = entry.get("visible_from_ms", 0)
    shown_until = entry.get("visible_until_ms", float("inf"))

    if end <= shown_from or start >= shown_until:
        return (
            "ineligible",
            f"{played} The required footage is outside that window. {reason}",
            source
        )

    forbidden_from = entry.get("forbidden_from_ms")

    if forbidden_from is not None and end > forbidden_from:
        return (
            "ineligible",
            f"{played} In it, {entry['forbidden']}. {reason}",
            source
        )

    return "eligible", f"{played} {reason}", source
