import re
import math
import pandas as pd


def extract_contribution_terms(question):

    pattern = re.compile(
        r"signed contribution terms published and effective on "
        r"(\d{4}-\d{2}-\d{2}).*?"
        r"\$(\d+(?:\.\d+)?)\s+per qualifying unit for "
        r"(ad_\d+)\s+and\s+"
        r"\$(\d+(?:\.\d+)?)\s+for\s+"
        r"(ad_\d+)",
        re.IGNORECASE | re.DOTALL
    )

    match = pattern.search(str(question))

    if not match:
        return {
            "status": "unavailable",
            "effective_date": None,
            "contributions": {}
        }

    effective_date, value1, ad1, value2, ad2 = match.groups()

    return {
        "status": "found",
        "effective_date": effective_date,
        "contributions": {
            ad1: float(value1),
            ad2: float(value2)
        }
    }


def _valid_number(value):

    if value is None:
        return None

    try:
        number = float(value)

        if not math.isfinite(number):
            return None

        return number

    except (TypeError, ValueError):
        return None


def resolve_contribution_terms(
    question,
    as_of,
    outcome_value_usd=None,
    incentive_cost_usd=None
):

    result = extract_contribution_terms(question)

    # Explicit dated signed terms take priority.
    if result["status"] == "found":

        if pd.Timestamp(result["effective_date"]) > pd.Timestamp(as_of):

            return {
                "status": "not_yet_effective",
                "effective_date": result["effective_date"],
                "contributions": {}
            }

        return result

    # Fallback to structured request-level values.
    outcome_value = _valid_number(outcome_value_usd)
    incentive_cost = _valid_number(incentive_cost_usd)

    if outcome_value is not None:

        if incentive_cost is None:
            incentive_cost = 0.0

        return {
            "status": "request_value",
            "effective_date": None,
            "contributions": {},
            "default_contribution_per_unit_usd": round(
                outcome_value - incentive_cost,
                4
            )
        }

    return result