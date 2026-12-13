
import re
import pandas as pd


def extract_shared_cap_history(question):
    """
    Extract dated shared-cap announcements from
    the request question.
    """

    pattern = re.compile(
        r"shared cap published and effective on\s+"
        r"(\d{4}-\d{2}-\d{2})\s+"
        r"(?:was|is)\s+\$(\d+(?:\.\d+)?)",
        re.IGNORECASE
    )

    matches = pattern.findall(str(question))

    history = []

    for effective_date, amount in matches:

        history.append({
            "effective_date": effective_date,
            "capacity_usd": float(amount)
        })

    return history


def resolve_shared_cap(question, as_of):

    history = extract_shared_cap_history(question)

    if not history:
        return {
            "status": "no_shared_cap",
            "capacity_usd": None,
            "history": []
        }

    as_of = pd.Timestamp(as_of)

    eligible = [
        item for item in history
        if pd.Timestamp(item["effective_date"]) <= as_of
    ]

    if not eligible:
        return {
            "status": "not_yet_effective",
            "capacity_usd": None,
            "history": history
        }

    latest = max(
        eligible,
        key=lambda item: item["effective_date"]
    )

    return {
        "status": "found",
        "capacity_usd": latest["capacity_usd"],
        "effective_date": latest["effective_date"],
        "history": history
    }
def extract_shared_cap_ad_ids(question):
    """
    Extract the ad variants covered by a shared cap.
    Example:
    'The shared cap covers ad_135 and ad_136 together.'
    """

    pattern = re.compile(
        r"shared\s+cap\s+covers\s*"
        r"(ad_\d+)\s+and\s+(ad_\d+)\s+together",
        re.IGNORECASE
    )

    match = pattern.search(str(question))

    if not match:
        return {
            "status": "no_shared_cap_ads",
            "ad_ids": []
        }

    return {
        "status": "found",
        "ad_ids": [match.group(1), match.group(2)]
    }