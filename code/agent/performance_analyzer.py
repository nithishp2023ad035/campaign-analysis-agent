
import pandas as pd

from agent.report_resolver import (
    resolve_primary_outcome,
    resolve_secondary_metric
)

from agent.value_terms import resolve_contribution_terms


def analyze_case(request, scopes, deliveries, outcomes, secondary):

    if isinstance(request, pd.Series):
        request = request.to_dict()

    case_id = request["case_id"]
    as_of = request["as_of"]

    success_event = request["success_event"]
    secondary_metric = request["secondary_metric"]

    # --------------------------------------------------
    # STEP 1: Resolve contribution terms
    # --------------------------------------------------

    contribution_terms = resolve_contribution_terms(
        request.get("question", ""),
        as_of,
        request.get("outcome_value_usd"),
        request.get("incentive_cost_usd")
    )

    contributions = contribution_terms.get(
        "contributions", {}
    )

    # --------------------------------------------------
    # STEP 2: Find eligible scopes for this case
    # --------------------------------------------------

    case_scopes = scopes[
        (scopes["case_id"] == case_id) &
        (scopes["eligible"] == 1)
    ].copy()

    if case_scopes.empty:
        return {
            "case_id": case_id,
            "status": "no_eligible_scopes",
            "deliveries": [],
            "total_spend_usd": 0.0,
            "contribution_terms": contribution_terms
        }

    scope_ids = case_scopes["scope_id"].tolist()

    # --------------------------------------------------
    # STEP 3: Retrieve deliveries
    # --------------------------------------------------

    case_deliveries = deliveries[
        deliveries["scope_id"].isin(scope_ids)
    ].copy()

    case_deliveries["delivery_date"] = pd.to_datetime(
        case_deliveries["delivery_date"]
    )

    as_of_date = pd.Timestamp(as_of)

    case_deliveries = case_deliveries[
        case_deliveries["delivery_date"] <= as_of_date
    ]

    # --------------------------------------------------
    # STEP 4: Analyze each delivery
    # --------------------------------------------------

    results = []

    for _, delivery in case_deliveries.iterrows():

        delivery_id = delivery["delivery_id"]
        ad_id = delivery["ad_id"]

        spend = float(delivery["spend_usd"])

        # Resolve primary outcome
        primary = resolve_primary_outcome(
            outcomes,
            delivery_id,
            success_event,
            as_of
        )

        # Resolve secondary metric
        secondary_result = resolve_secondary_metric(
            secondary,
            delivery_id,
            secondary_metric,
            as_of
        )

        # --------------------------------------------------
        # STEP 5: Cost per confirmed outcome
        # --------------------------------------------------

        outcome_count = primary["value"]

        confirmed = (
            primary["status"] == "confirmed"
            and outcome_count is not None
        )

        if confirmed and outcome_count > 0:

            cost_per_outcome = round(
                spend / outcome_count,
                4
            )

        else:
            cost_per_outcome = None

        # --------------------------------------------------
        # STEP 6: Contribution and unit economics
        # --------------------------------------------------

        contribution_per_unit = contributions.get(
            ad_id,
            contribution_terms.get("default_contribution_per_unit_usd")
        )

        net_contribution_per_unit = None
        net_contribution_per_dollar = None

        gross_contribution = None
        historical_net_value = None

        if (
            confirmed
            and outcome_count > 0
            and contribution_per_unit is not None
        ):

            gross_contribution = round(
                outcome_count * contribution_per_unit,
                2
            )

            historical_net_value = round(
                gross_contribution - spend,
                2
            )

            if cost_per_outcome is not None:

                net_contribution_per_unit = round(
                    contribution_per_unit - cost_per_outcome,
                    4
                )

                net_contribution_per_dollar = round(
                    (contribution_per_unit / cost_per_outcome) - 1,
                    4
                )

        # --------------------------------------------------
        # STEP 7: Check secondary metric limit
        # --------------------------------------------------

        secondary_value = secondary_result["value"]

        operator = request["secondary_operator"]
        limit = request["secondary_limit_pct"]

        meets_limit = None

        if (
            secondary_result["status"] == "confirmed"
            and secondary_value is not None
        ):

            if operator == "<=":
                meets_limit = secondary_value <= limit

            elif operator == ">=":
                meets_limit = secondary_value >= limit

        # --------------------------------------------------
        # STEP 8: Store delivery analysis
        # --------------------------------------------------

        results.append({

            "delivery_id": delivery_id,

            "scope_id": delivery["scope_id"],

            "ad_id": ad_id,

            "delivery_date": str(
                delivery["delivery_date"].date()
            ),

            "spend_usd": round(spend, 2),

            "impressions": int(delivery["impressions"]),

            "clicks": int(delivery["clicks"]),

            "interactions": int(delivery["interactions"]),

            "primary_outcome": primary,

            "cost_per_outcome_usd": cost_per_outcome,

            "contribution_per_unit_usd": contribution_per_unit,

            "gross_contribution_usd": gross_contribution,

            "net_contribution_per_unit_usd": net_contribution_per_unit,

            "net_contribution_per_dollar": net_contribution_per_dollar,

            "historical_net_value_usd": historical_net_value,

            "secondary_metric": secondary_result,

            "secondary_meets_limit": meets_limit

        })

    # --------------------------------------------------
    # STEP 9: Case-level summary
    # --------------------------------------------------

    total_spend = sum(
        item["spend_usd"]
        for item in results
    )

    confirmed_outcomes = sum(
        item["primary_outcome"]["value"]
        for item in results
        if (
            item["primary_outcome"]["status"] == "confirmed"
            and item["primary_outcome"]["value"] is not None
        )
    )

    gross_values = [
        item["gross_contribution_usd"]
        for item in results
        if item["gross_contribution_usd"] is not None
    ]

    net_values = [
        item["historical_net_value_usd"]
        for item in results
        if item["historical_net_value_usd"] is not None
    ]

    total_gross_contribution = (
        round(sum(gross_values), 2)
        if gross_values else None
    )

    total_historical_net_value = (
        round(sum(net_values), 2)
        if net_values else None
    )

    return {

        "case_id": case_id,

        "status": "analyzed",

        "objective": request["objective"],

        "budget_usd": float(request["budget_usd"]),

        "total_spend_usd": round(total_spend, 2),

        "confirmed_outcomes_observed": confirmed_outcomes,

        "contribution_terms": contribution_terms,

        "total_gross_contribution_usd": total_gross_contribution,

        "total_historical_net_value_usd": total_historical_net_value,

        "deliveries": results

    }
