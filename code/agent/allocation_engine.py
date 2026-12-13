import math
import re
import pandas as pd

from agent.creative_eligibility import (
    evaluate_delivery_creative_eligibility
)

from agent.limit_resolver import resolve_ad_limit

from agent.shared_cap_resolver import (
    resolve_shared_cap,
    extract_shared_cap_ad_ids
)


def _requires_indivisible_block(question):
    text = " ".join(str(question).lower().split())

    return (
        "no partial blocks" in text
        and "complete block" in text
        and "signed amount" in text
    )


def _signed_block_price(candidate):
    ad_limit = candidate.get("ad_limit", {})

    if ad_limit.get("status") != "approved":
        return None

    reason = str(ad_limit.get("reason", ""))
    normalized = reason.lower().replace(" ", "")

    if (
        "signed" not in normalized
        or "indivisible" not in normalized
        or "nopartialplacement" not in normalized
    ):
        return None

    match = re.search(
        r"\$([\d,]+(?:\.\d{1,2})?)\s+total",
        reason,
        re.IGNORECASE
    )

    if not match:
        return None

    return float(match.group(1).replace(",", ""))


def _aggregate_placement(items, request):
    """
    Aggregate delivery-level evidence into one ad/scope placement.
    """

    spend = sum(x["spend_usd"] for x in items)

    primary_results = [
        x["primary_outcome"] for x in items
    ]

    secondary_results = [
        x["secondary_metric"] for x in items
    ]

    primary_statuses = [
        x["status"] for x in primary_results
    ]

    secondary_statuses = [
        x["status"] for x in secondary_results
    ]

    # Primary evidence
    if all(s == "confirmed" for s in primary_statuses):

        outcomes = sum(
            float(x["value"])
            for x in primary_results
            if x["value"] is not None
        )

        primary_status = "confirmed"

    else:
        outcomes = None

        if "partial_window" in primary_statuses:
            primary_status = "partial_window"

        elif "pending" in primary_statuses:
            primary_status = "pending"

        else:
            primary_status = "unavailable"

    cpo = None

    if (
        primary_status == "confirmed"
        and outcomes is not None
        and outcomes > 0
    ):
        cpo = round(spend / outcomes, 4)

    # Secondary evidence
    if all(s == "confirmed" for s in secondary_statuses):

        valid_counts = all(
            x.get("numerator") is not None
            and x.get("denominator") is not None
            and float(x["denominator"]) > 0
            for x in secondary_results
        )

        if valid_counts:

            numerator = sum(
                float(x["numerator"])
                for x in secondary_results
            )

            denominator = sum(
                float(x["denominator"])
                for x in secondary_results
            )

            secondary_value = (
                numerator / denominator * 100
            )

            secondary_status = "confirmed"

        else:
            numerator = None
            denominator = None
            secondary_value = None
            secondary_status = "unavailable"

    else:
        numerator = None
        denominator = None
        secondary_value = None

        if "partial_window" in secondary_statuses:
            secondary_status = "partial_window"

        elif "pending" in secondary_statuses:
            secondary_status = "pending"

        else:
            secondary_status = "unavailable"

    operator = request["secondary_operator"]
    limit = float(request["secondary_limit_pct"])

    meets_limit = None

    if secondary_status == "confirmed":

        if operator == "<=":
            meets_limit = secondary_value <= limit

        elif operator == ">=":
            meets_limit = secondary_value >= limit

    # Contribution evidence
    contribution_values = [
        x["contribution_per_unit_usd"]
        for x in items
        if x["contribution_per_unit_usd"] is not None
    ]

    contribution_per_unit = (
        contribution_values[0]
        if contribution_values
        and len(contribution_values) == len(items)
        and len(set(contribution_values)) == 1
        else None
    )

    gross_contribution = None
    historical_net_value = None
    net_contribution_per_dollar = None

    if (
        contribution_per_unit is not None
        and outcomes is not None
        and primary_status == "confirmed"
    ):

        gross_contribution = outcomes * contribution_per_unit

        historical_net_value = gross_contribution - spend

        if cpo is not None and cpo > 0:

            net_contribution_per_dollar = (
                contribution_per_unit / cpo
            ) - 1

    return {
        "ad_id": items[0]["ad_id"],
        "scope_id": items[0]["scope_id"],
        "delivery_ids": [
            x["delivery_id"] for x in items
        ],
        "spend_usd": round(spend, 2),
        "qualifying_outcomes": outcomes,
        "primary_status": primary_status,
        "cost_per_outcome_usd": cpo,
        "secondary_value": (
            round(secondary_value, 4)
            if secondary_value is not None else None
        ),
        "secondary_status": secondary_status,
        "secondary_numerator": numerator,
        "secondary_denominator": denominator,
        "secondary_meets_limit": meets_limit,
        "contribution_per_unit_usd": contribution_per_unit,
        "gross_contribution_usd": gross_contribution,
        "historical_net_value_usd": historical_net_value,
        "net_contribution_per_dollar": net_contribution_per_dollar
    }


def _candidate_score(candidate, objective):

    if objective == "cost_per_outcome":

        value = candidate["cost_per_outcome_usd"]

        return (
            value if value is not None else float("inf")
        )

    if objective == "max_confirmed_outcomes":

        return -float(
            candidate["qualifying_outcomes"] or 0
        )

    if objective == "net_value":

        value = candidate["net_contribution_per_dollar"]

        return (
            -value if value is not None else float("inf")
        )

    return float("inf")


def allocate_budget(
    request,
    performance_analysis,
    scopes,
    limits,
    video_segments=None,
    ads=None
):
    """
    Allocate budget to placements with confirmed primary evidence,
    confirmed secondary-limit compliance and compliant creative evidence.

    Returns allocation records, unallocated budget and diagnostics.
    """

    if isinstance(request, pd.Series):
        request = request.to_dict()

    case_id = request["case_id"]

    budget = max(
        0.0,
        float(request["budget_usd"])
    )

    objective = request["objective"]
    as_of = request["as_of"]

    question = request.get("question", "")

    # Eligible scopes only.
    eligible_scopes = scopes[
        (scopes["case_id"] == case_id)
        & (scopes["eligible"] == 1)
    ].copy()

    scope_capacity = {}

    for _, row in eligible_scopes.iterrows():

        raw_capacity = row["max_spend_usd"]

        if pd.isna(raw_capacity):
            capacity = budget

        else:
            capacity = max(
                0.0,
                float(raw_capacity)
            )

        scope_capacity[row["scope_id"]] = capacity

    # Aggregate delivery evidence by ad and scope.
    grouped = {}

    for item in performance_analysis.get("deliveries", []):

        key = (
            item["ad_id"],
            item["scope_id"]
        )

        grouped.setdefault(key, []).append(item)

    candidates = []

    for (ad_id, scope_id), items in grouped.items():

        if scope_id not in scope_capacity:
            continue

        candidate = _aggregate_placement(
            items,
            request
        )

        candidate["scope_capacity_usd"] = (
            scope_capacity[scope_id]
        )

        # Primary must be confirmed.
        if candidate["primary_status"] != "confirmed":
            continue

        if candidate["qualifying_outcomes"] is None:
            continue

        if candidate["qualifying_outcomes"] <= 0:
            continue

        # Secondary must be confirmed and pass.
        if (
            candidate["secondary_status"] != "confirmed"
            or candidate["secondary_meets_limit"] is not True
        ):
            continue

        # Resolve ad-specific cap.
        ad_limit = resolve_ad_limit(
            limits,
            scope_id,
            ad_id,
            as_of
        )

        candidate["ad_limit"] = ad_limit

        if ad_limit["status"] == "blocked":
            continue

        if ad_limit["status"] == "not_yet_effective":
            candidate["ad_capacity_usd"] = None

        elif ad_limit["status"] == "approved":
            candidate["ad_capacity_usd"] = (
                ad_limit["capacity_usd"]
            )

        else:
            candidate["ad_capacity_usd"] = None

        # Creative eligibility checks.
        creative_results = []

        if video_segments is not None and ads is not None:

            for delivery_id in candidate["delivery_ids"]:

                creative_result = (
                    evaluate_delivery_creative_eligibility(
                        limits=limits,
                        scope_id=scope_id,
                        ad_id=ad_id,
                        delivery_id=delivery_id,
                        as_of=as_of,
                        video_segments=video_segments,
                        ads=ads
                    )
                )

                creative_results.append(
                    creative_result
                )

        candidate["creative_eligibility"] = (
            creative_results
        )

        # Every delivery must be eligible or unrestricted.
        # Unknown or unverified active restrictions are rejected.
        if video_segments is not None and ads is not None:

            if (
                len(creative_results)
                != len(candidate["delivery_ids"])
            ):
                continue

            if any(
                result["eligibility_status"]
                not in ("eligible", "unrestricted")
                for result in creative_results
            ):
                continue

        # Candidate must have a usable objective score.
        score = _candidate_score(
            candidate,
            objective
        )

        if score == float("inf"):
            continue

        candidate["ranking_score"] = score

        candidates.append(candidate)

    # Resolve any shared cap described in the request.
    shared_cap = resolve_shared_cap(
        question,
        as_of
    )

    shared_ads = extract_shared_cap_ad_ids(
        question
    )

    shared_ad_ids = set(
        shared_ads.get("ad_ids", [])
    )

    shared_remaining = (
        float(shared_cap["capacity_usd"])
        if shared_cap["status"] == "found"
        else None
    )

    # Special handling for signed, indivisible bookings.
    if _requires_indivisible_block(question):

        allocations = []

        remaining_budget = budget

        scope_remaining = dict(scope_capacity)

        eligible_blocks = []

        for candidate in candidates:

            block_price = _signed_block_price(
                candidate
            )

            if block_price is None or block_price <= 0:
                continue

            if block_price > budget:
                continue

            if block_price > candidate["scope_capacity_usd"]:
                continue

            ad_capacity = candidate["ad_capacity_usd"]

            if (
                ad_capacity is None
                or block_price > ad_capacity
            ):
                continue

            ad_id = candidate["ad_id"]

            if (
                shared_remaining is not None
                and ad_id in shared_ad_ids
                and block_price > shared_remaining
            ):
                continue

            historical_spend = candidate["spend_usd"]

            historical_outcomes = (
                candidate["qualifying_outcomes"]
            )

            if historical_spend <= 0:
                continue

            projected_outcomes = math.floor(
                (block_price / historical_spend)
                * historical_outcomes
            )

            if projected_outcomes <= 0:
                continue

            candidate["signed_block_price_usd"] = (
                block_price
            )

            candidate["projected_qualifying_outcomes"] = (
                projected_outcomes
            )

            eligible_blocks.append(candidate)

        eligible_blocks.sort(
            key=lambda x: (
                -x["projected_qualifying_outcomes"],
                x["signed_block_price_usd"],
                x["scope_id"],
                x["ad_id"]
            )
        )

        if eligible_blocks:

            selected = eligible_blocks[0]

            allocation = (
                selected["signed_block_price_usd"]
            )

            allocations = [{
                "ad_variant_id": selected["ad_id"],
                "scope": {
                    "scope_id": selected["scope_id"]
                },
                "allocation_usd": allocation
            }]

            remaining_budget = round(
                budget - allocation,
                2
            )

            scope_remaining = dict(scope_capacity)

            scope_remaining[selected["scope_id"]] = round(
                scope_remaining[selected["scope_id"]]
                - allocation,
                2
            )

            if (
                shared_remaining is not None
                and selected["ad_id"] in shared_ad_ids
            ):

                shared_remaining = round(
                    shared_remaining - allocation,
                    2
                )

        return {
            "case_id": case_id,
            "allocations": allocations,
            "unallocated_budget_usd": round(
                max(0.0, remaining_budget),
                2
            ),
            "qualified_candidates": candidates,
            "scope_remaining_usd": scope_remaining,
            "shared_cap_remaining_usd": shared_remaining
        }

    # Rank best-performing placements first.
    candidates.sort(
        key=lambda x: (
            x["ranking_score"],
            x["scope_id"],
            x["ad_id"]
        )
    )

    allocations = []

    remaining_budget = budget

    scope_remaining = dict(scope_capacity)

    ad_remaining = {}

    for candidate in candidates:

        if remaining_budget <= 0:
            break

        ad_id = candidate["ad_id"]

        scope_id = candidate["scope_id"]

        # Shared cap applies to the named ads collectively.
        if (
            shared_remaining is not None
            and ad_id in shared_ad_ids
            and shared_remaining <= 0
        ):
            continue

        scope_room = scope_remaining.get(
            scope_id,
            0.0
        )

        if scope_room <= 0:
            continue

        # Initialize ad capacity.
        ad_key = (
            ad_id,
            scope_id
        )

        if ad_key not in ad_remaining:

            explicit_capacity = (
                candidate["ad_capacity_usd"]
            )

            if explicit_capacity is None:
                ad_remaining[ad_key] = float("inf")

            else:
                ad_remaining[ad_key] = max(
                    0.0,
                    float(explicit_capacity)
                )

        ad_room = ad_remaining[ad_key]

        if ad_room <= 0:
            continue

        allocation = min(
            remaining_budget,
            scope_room,
            ad_room
        )

        if (
            shared_remaining is not None
            and ad_id in shared_ad_ids
        ):

            allocation = min(
                allocation,
                shared_remaining
            )

        allocation = round(
            allocation,
            2
        )

        if allocation <= 0:
            continue

        allocations.append({
            "ad_variant_id": ad_id,
            "scope": {
                "scope_id": scope_id
            },
            "allocation_usd": allocation
        })

        remaining_budget = round(
            remaining_budget - allocation,
            2
        )

        scope_remaining[scope_id] = round(
            scope_room - allocation,
            2
        )

        ad_remaining[ad_key] -= allocation

        if (
            shared_remaining is not None
            and ad_id in shared_ad_ids
        ):

            shared_remaining = round(
                shared_remaining - allocation,
                2
            )

    return {
        "case_id": case_id,
        "allocations": allocations,
        "unallocated_budget_usd": round(
            max(0.0, remaining_budget),
            2
        ),
        "qualified_candidates": candidates,
        "scope_remaining_usd": scope_remaining,
        "shared_cap_remaining_usd": shared_remaining
    }