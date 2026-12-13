
import pandas as pd


def resolve_ad_limit(
    limits,
    scope_id,
    ad_id,
    as_of
):
    """
    Resolve the latest applicable ad limit for one
    specific scope and ad.

    Both reported_on and effective_on must be
    on or before the decision date.
    """

    as_of = pd.Timestamp(as_of)

    matching = limits[
        (limits["scope_id"] == scope_id) &
        (limits["ad_id"] == ad_id)
    ].copy()

    if matching.empty:
        return {
            "status": "no_explicit_limit",
            "scope_id": scope_id,
            "ad_id": ad_id,
            "capacity_usd": None,
            "reason": "No explicit ad-specific limit found."
        }

    matching["effective_on"] = pd.to_datetime(
        matching["effective_on"]
    )

    matching["reported_on"] = pd.to_datetime(
        matching["reported_on"]
    )

    # Only use records both known and effective
    # by the decision date.
    matching = matching[
        (matching["effective_on"] <= as_of) &
        (matching["reported_on"] <= as_of)
    ]

    if matching.empty:
        return {
            "status": "not_yet_effective",
            "scope_id": scope_id,
            "ad_id": ad_id,
            "capacity_usd": None,
            "reason": "No limit was both reported and effective by the decision date."
        }

    # Select the latest applicable record.
    matching = matching.sort_values(
        ["effective_on", "reported_on"],
        ascending=[False, False]
    )

    selected = matching.iloc[0]

    max_spend = float(selected["max_spend_usd"])

    remaining = selected["remaining_capacity"]

    # max_spend_usd is the monetary approval limit.
    # remaining_capacity is retained as separate capacity metadata.
    capacity = max_spend

    reason = str(selected["reason"])

    return {
        "status": "approved" if capacity > 0 else "blocked",

        "scope_id": scope_id,

        "ad_id": ad_id,

        "capacity_usd": round(capacity, 2),

        "max_spend_usd": round(max_spend, 2),

        "remaining_capacity_usd": (
            float(remaining)
            if pd.notna(remaining)
            else None
        ),

        "effective_on": str(
            selected["effective_on"].date()
        ),

        "reported_on": str(
            selected["reported_on"].date()
        ),

        "limit_id": selected["limit_id"],

        "reason": reason
    }
