import csv
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "dataset"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agent.creative_eligibility import (
    evaluate_delivery_creative_eligibility
)
from agent.creative_rules import CREATIVE_RULES
from agent.performance_analyzer import analyze_case
from agent.allocation_engine import (
    allocate_budget,
    _aggregate_placement
)
from agent.creative_analyzer import analyze_creative_evidence
from agent.comparison_analyzer import analyze_comparisons


DATABASES = {
    "scopes": ("case_scopes.sqlite", "case_scopes"),
    "deliveries": ("delivery_report.sqlite", "delivery_report"),
    "outcomes": ("outcome_reports.sqlite", "outcome_reports"),
    "secondary": ("secondary_reports.sqlite", "secondary_reports"),
    "limits": ("ad_limits.sqlite", "ad_limits"),
    "ab_tests": ("ab_tests.sqlite", "ab_tests"),
    "video_segments": (
        "video_segment_metrics.sqlite",
        "video_segment_metrics"
    ),
    "ads": ("ads.sqlite", "ads"),
}


def load_sqlite_table(filename, table_name):
    db_path = DATASET / filename

    with sqlite3.connect(db_path) as connection:
        return pd.read_sql_query(
            f"SELECT * FROM {table_name}",
            connection
        )


def load_campaign_briefs():
    briefs = {}

    for path in (DATASET / "campaign_briefs").glob("*.md"):
        content = path.read_text(encoding="utf-8")

        for line in content.splitlines():
            if "**Campaign ID**" in line:
                campaign_id = line.split("`")[1]
                briefs[campaign_id] = content
                break

    return briefs


def load_inputs():
    requests = pd.read_csv(DATASET / "marketing_requests.csv")

    tables = {
        key: load_sqlite_table(filename, table_name)
        for key, (filename, table_name) in DATABASES.items()
    }

    return {
        "requests": requests,
        "tables": tables,
        "briefs": load_campaign_briefs(),
    }


def build_decision_metrics(request, performance):
    grouped = {}

    for delivery in performance.get("deliveries", []):
        key = (delivery["ad_id"], delivery["scope_id"])
        grouped.setdefault(key, []).append(delivery)

    metrics = []

    for (ad_id, scope_id), items in sorted(grouped.items()):
        placement = _aggregate_placement(items, request)
        objective = request["objective"]

        if objective == "net_value":
            net_value = placement["historical_net_value_usd"]

            primary = {
                "name": "net_value",
                "unit": "USD",
                "value": (
                    round(net_value, 2)
                    if net_value is not None else None
                ),
                "status": (
                    "confirmed"
                    if net_value is not None
                    else "unavailable"
                )
            }
        elif objective == "max_confirmed_outcomes":
            primary = {
                "name": 'max_confirmed_outcomes',
                "value": placement["qualifying_outcomes"],
                "unit": 'count',
                "status": placement["primary_status"]
            }

        else:
            primary = {
                "name": "cost_per_outcome",
                "value": placement["cost_per_outcome_usd"],
                "unit": "USD",
                "status": placement["primary_status"]
            }

        secondary = {
            "name": request["secondary_metric"],
            "value": placement["secondary_value"],
            "unit": "percent",
            "status": placement["secondary_status"],
            "operator": request["secondary_operator"],
            "limit": float(request["secondary_limit_pct"]),
            "meets_limit": placement["secondary_meets_limit"]
        }

        metrics.append({
            "ad_variant_id": ad_id,
            "scope": {"scope_id": scope_id},
            "spend_usd": placement["spend_usd"],
            "qualifying_outcomes": placement["qualifying_outcomes"],
            "primary": primary,
            "secondary": secondary
        })

    return metrics


def build_evidence_refs(
    request,
    performance,
    allocation,
    creative,
    tables
):
    refs = []
    seen = set()

    def add(source_id, detail, extend=False):
        if not source_id:
            return

        key = (str(source_id), str(detail)) if extend else str(source_id)

        if key not in seen:
            refs.append({
                "source_id": str(source_id),
                "detail": str(detail)
            })
            seen.add(key)
            seen.add(str(source_id))

    case_id = request["case_id"]

    add(
        case_id,
        f"Objective: {request['objective']}; "
        f"budget: ${float(request['budget_usd']):.2f}; "
        f"evidence cutoff: {request['as_of']}."
    )

    # Eligible placement evidence
    case_scopes = tables["scopes"][
        tables["scopes"]["case_id"] == case_id
    ]

    for _, scope in case_scopes.iterrows():
        if scope["eligible"] == 1:
            raw_cap = scope["max_spend_usd"]

            if pd.isna(raw_cap):
                cap_description = "not specified"
            else:
                cap_description = f"${float(raw_cap):.2f}"

            add(
                scope["scope_id"],
                f"Eligible placement in {scope['region']}. "
                f"Spend cap: {cap_description}."
            )

    # Delivery and performance evidence
    for delivery in performance.get("deliveries", []):
        delivery_id = delivery["delivery_id"]

        add(
            delivery_id,
            f"{delivery['ad_id']} ran on {delivery['delivery_date']}; "
            f"spend ${delivery['spend_usd']:.2f}; "
            f"{delivery['impressions']} impressions and "
            f"{delivery['clicks']} clicks."
        )

        primary = delivery.get("primary_outcome", {})

        if primary.get("report_id"):
            add(
                primary["report_id"],
                f"{primary.get('value')} qualifying outcomes; "
                f"status: {primary.get('status')}."
            )

        secondary = delivery.get("secondary_metric", {})

        if secondary.get("report_id"):
            add(
                secondary["report_id"],
                f"{request['secondary_metric']}: "
                f"{secondary.get('numerator')} / "
                f"{secondary.get('denominator')}; "
                f"value: {secondary.get('value')}%; "
                f"status: {secondary.get('status')}."
            )

    # Creative decisions: the signed rule and what was observed
    labels = {
        "manual_visual_review": "Manual visual review",
        "assistant_frame_review": "AI frame review",
        "ad_record": "Ad record",
    }
    limit_reasons = dict(zip(
        tables["limits"]["limit_id"],
        tables["limits"]["reason"]
    ))

    for result in creative.get("eligibility_results", []):
        status = result.get("eligibility_status")
        limit_id = result.get("limit_id")

        if result.get("limit_status") == "blocked":
            add(
                limit_id,
                f"Zero spend approved for {result['ad_id']} in "
                f"{result['scope_id']}: {limit_reasons.get(limit_id)}"
            )
            continue

        if status == "unrestricted":
            continue

        add(
            limit_id,
            f"Signed requirement: {limit_reasons.get(limit_id)}"
        )

        source = labels.get(result.get("evidence_source"), "No review")

        add(
            result["ad_id"],
            f"{source}; {result['delivery_id']} is {status}: "
            f"{result['reason']}",
            extend=True
        )

    # Approved ad-limit evidence
    for candidate in allocation.get("qualified_candidates", []):
        limit = candidate.get("ad_limit", {})

        if limit.get("limit_id"):
            add(
                limit["limit_id"],
                limit.get(
                    "reason",
                    "Approved placement limit."
                )
            )

    # Completed comparison evidence
    for comparison in creative.get("completed_comparisons", []):
        arm_dates = [
            arm.get("reported_on")
            for arm in comparison.get("arms", [])
            if arm.get("reported_on")
        ]

        reported_on = max(arm_dates) if arm_dates else "unknown"

        add(
            comparison.get("comparison_id"),
            f"Completed comparison; arm evidence reported by "
            f"{reported_on}."
        )

    # Video measurement evidence
    for segment in creative.get("video_insights", []):
        add(
            segment.get("segment_report_id"),
            f"Video measurement for {segment['ad_variant_id']}: "
            f"{segment['segment_start_ms']}–"
            f"{segment['segment_end_ms']} ms; "
            f"{segment['cta_clicks']} CTA clicks. "
            "Engagement evidence, not a confirmed conversion rate."
        )

    return refs


def build_creative_recommendations(
    request,
    allocation,
    creative
):
    """
    Generate placement-specific creative recommendations
    using verified delivery eligibility evidence.
    """

    recommendations = []

    eligibility_results = creative.get(
        "eligibility_results",
        []
    )

    for result in eligibility_results:

        status = result.get("eligibility_status")

        if status not in (
            "ineligible",
            "insufficient_evidence"
        ):
            continue

        # A zero cap (stock, slots) is not something a creative
        # edit can fix, so it gets no creative recommendation.
        if result.get("limit_status") == "blocked":
            continue

        ad_id = result.get("ad_id")
        delivery_id = result.get("delivery_id")
        limit_id = result.get("limit_id")
        required_screen = result.get("required_screen")
        reason = result.get("reason", "")

        if required_screen in CREATIVE_RULES:
            _, element, fix = CREATIVE_RULES[required_screen]
        else:
            element = "delivered creative"
            fix = "Review the signed placement requirement."

        if status == "ineligible":

            proposed_change = f"{fix} Observed: {reason}"

        elif reason.startswith("The played window"):

            proposed_change = (
                "Obtain the playback segment records for this "
                "delivery before approving this creative. " + reason
            )

        else:

            proposed_change = (
                "Obtain additional verified visual evidence "
                "from the actual delivered placement before "
                "approving this creative. "
                + reason
            )

        reference_parts = [
            f"Delivery: {delivery_id}"
        ]

        if limit_id:
            reference_parts.append(
                f"Signed restriction: {limit_id}"
            )

        if required_screen:
            reference_parts.append(
                f"Required screen: {required_screen}"
            )

        recommendations.append({
            "ad_variant_id": ad_id,
            "element": element,
            "proposed_change": proposed_change,
            "reference": "; ".join(reference_parts)
        })

    return recommendations


def build_proposed_comparison(request, allocation):
    """
    Do not generate hardcoded or speculative A/B comparisons.
    Completed comparisons are handled by the comparison analyzer.
    """
    return []


def build_rationale(request, performance, allocation):
    allocations = allocation.get("allocations", [])
    candidates = allocation.get("qualified_candidates", [])

    if not allocations:
        return (
            "No placement received an allocation under the current "
            "confirmed primary and secondary evidence and applicable "
            "spending constraints. Unallocated budget is retained."
        )

    if request["objective"] == "cost_per_outcome":
        selected = allocations[0]

        matching = [
            item for item in candidates
            if item["ad_id"] == selected["ad_variant_id"]
            and item["scope_id"] == selected["scope"]["scope_id"]
        ]

        if matching:
            candidate = matching[0]
            cpo = candidate.get("cost_per_outcome_usd")

            if cpo is not None:
                return (
                    f"Prioritize {candidate['ad_id']} in "
                    f"{candidate['scope_id']} based on its confirmed "
                    f"cost per outcome of ${cpo:.4f}. "
                    "The allocation is subject to eligible placement, "
                    "secondary metric and approved spending limits."
                )

    if request["objective"] == "net_value":
        return (
            "Allocate to eligible placements supported by the "
            "available net-value evidence, while respecting "
            "applicable placement and advertising limits."
        )

    return (
        "Allocate available budget to eligible placements supported "
        "by confirmed evidence and applicable spending constraints."
    )


def build_comparisons(comparisons):
    formatted = []

    for comparison in comparisons.get(
        "completed_comparisons", []
    ):
        arms = comparison.get("arms", [])

        arm_ids = [
            arm["arm_id"]
            for arm in arms
        ]

        findings = []
        comparable_results = []

        for arm in arms:
            finding = arm.get("finding", {})

            if not isinstance(finding, dict):
                findings.append(
                    f'{arm["arm_id"]}: {finding}'
                )
                continue

            parts = [arm["arm_id"]]

            outcomes = finding.get("confirmed_outcomes")
            spend = finding.get("historical_spend_usd")
            cpo = finding.get("cost_per_outcome_usd")

            if outcomes is not None:
                parts.append(
                    f"{outcomes:g} confirmed outcomes"
                )

            if spend is not None:
                parts.append(
                    f"${spend:.2f} historical spend"
                )

            if cpo is not None:
                parts.append(
                    f"${cpo:.4f} cost per outcome"
                )

            secondary_value = finding.get("secondary_value")
            secondary_name = finding.get("secondary_metric")
            secondary_status = finding.get("secondary_status")
            secondary_limit = finding.get("secondary_limit")
            meets_limit = finding.get("secondary_meets_limit")

            if secondary_status == "confirmed":
                if secondary_value is not None:
                    detail = (
                        f"{secondary_name}: "
                        f"{secondary_value:.4f}%"
                    )

                    if secondary_limit is not None:
                        detail += f" (limit {secondary_limit}%)"

                    if meets_limit is True:
                        detail += ", passes limit"
                    elif meets_limit is False:
                        detail += ", fails limit"

                    parts.append(detail)

            else:
                parts.append(
                    f"{secondary_name}: {secondary_status}"
                )

            findings.append("; ".join(parts))

            if (
                finding.get("primary_status") == "confirmed"
                and cpo is not None
                and cpo > 0
            ):
                comparable_results.append({
                    "arm_id": arm["arm_id"],
                    "cost_per_outcome": cpo,
                    "outcomes": outcomes
                })

        # Observed comparison conclusion
        if len(comparable_results) >= 2:
            best = min(
                comparable_results,
                key=lambda item: item["cost_per_outcome"]
            )

            worst = max(
                comparable_results,
                key=lambda item: item["cost_per_outcome"]
            )

            if best["arm_id"] != worst["arm_id"]:
                improvement = (
                    (
                        worst["cost_per_outcome"]
                        - best["cost_per_outcome"]
                    )
                    / worst["cost_per_outcome"]
                ) * 100

                conclusion = (
                    f"Observed result: {best['arm_id']} had the "
                    f"lower cost per outcome "
                    f"(${best['cost_per_outcome']:.4f} versus "
                    f"${worst['cost_per_outcome']:.4f}), "
                    f"approximately {improvement:.1f}% lower. "
                    "This is an observed difference, not evidence "
                    "of statistical significance."
                )

                findings.append(conclusion)

        held_fixed = [
            item.replace(
                "Offerand destination",
                "Offer and destination"
            ) if isinstance(item, str) else item
            for item in comparison.get("held_fixed", [])
        ]

        formatted.append({
            "status": comparison.get("status", "analyzed"),
            "comparison_id": comparison.get("comparison_id"),
            "arms": arm_ids,
            "varied": comparison.get("varied", []),
            "held_fixed": held_fixed,
            "finding": " | ".join(findings)
        })

    return formatted

def process_case(request, tables):
    case_id = request["case_id"]
    as_of = pd.Timestamp(request["as_of"])

    scopes = tables["scopes"]

    eligible_scopes = scopes[
        (scopes["case_id"] == case_id) &
        (scopes["eligible"] == 1)
    ].copy()

    scope_ids = eligible_scopes["scope_id"].tolist()

    deliveries = tables["deliveries"]

    case_deliveries = deliveries[
        deliveries["scope_id"].isin(scope_ids) &
        (
            pd.to_datetime(deliveries["delivery_date"])
            <= as_of
        )
    ].copy()

    performance = analyze_case(
        request,
        scopes,
        case_deliveries,
        tables["outcomes"],
        tables["secondary"]
    )

    allocation = allocate_budget(
        request,
        performance,
        scopes,
        tables["limits"],
        video_segments=tables["video_segments"],
        ads=tables["ads"]
    )

    creative = analyze_creative_evidence(
        request,
        case_deliveries,
        tables["ab_tests"],
        tables["video_segments"],
        tables["ads"]
    )

    # Evaluate every delivery independently.
    # This includes deliveries rejected by allocation filters.
    eligibility_results = []

    for _, delivery in case_deliveries.iterrows():

        result = evaluate_delivery_creative_eligibility(
            limits=tables["limits"],
            scope_id=delivery["scope_id"],
            ad_id=delivery["ad_id"],
            delivery_id=delivery["delivery_id"],
            as_of=as_of,
            video_segments=tables["video_segments"],
            ads=tables["ads"]
        )

        eligibility_results.append(result)

    creative["eligibility_results"] = eligibility_results

    comparisons = analyze_comparisons(
        creative,
        performance,
        request
    )

    formatted_comparisons = build_comparisons(comparisons)

    decision_metrics = build_decision_metrics(
        request,
        performance
    )

    return {
        "case_id": case_id,
        "performance": performance,
        "allocation": allocation,
        "decision_metrics": decision_metrics,
        "creative": creative,
        "comparisons": formatted_comparisons,
    }



def generate_output():
    data = load_inputs()

    columns = [
        "case_id",
        "allocations_json",
        "unallocated_budget_usd",
        "decision_metrics_json",
        "creative_recommendations_json",
        "comparisons_json",
        "evidence_refs_json",
        "rationale"
    ]

    rows = []
    errors = []

    for _, request in data["requests"].iterrows():
        try:
            result = process_case(request, data["tables"])

            creative_recommendations = build_creative_recommendations(
                request,
                result["allocation"],
                result["creative"]
            )

            proposed_comparison = build_proposed_comparison(
                request,
                result["allocation"]
            )

            comparisons = (
                result["comparisons"] + proposed_comparison
            )

            evidence_refs = build_evidence_refs(
                request,
                result["performance"],
                result["allocation"],
                result["creative"],
                data["tables"]
            )

            rationale = build_rationale(
                request,
                result["performance"],
                result["allocation"]
            )

            row = {
                "case_id": request["case_id"],

                "allocations_json": json.dumps(
                    result["allocation"].get("allocations", []),
                    ensure_ascii=False,
                    separators=(",", ":"),
                    allow_nan=False
                ),

                "unallocated_budget_usd": result["allocation"].get(
                    "unallocated_budget_usd"
                ),

                "decision_metrics_json": json.dumps(
                    result["decision_metrics"],
                    ensure_ascii=False,
                    separators=(",", ":"),
                    allow_nan=False
                ),

                "creative_recommendations_json": json.dumps(
                    creative_recommendations,
                    ensure_ascii=False,
                    separators=(",", ":"),
                    allow_nan=False
                ),

                "comparisons_json": json.dumps(
                    comparisons,
                    ensure_ascii=False,
                    separators=(",", ":"),
                    allow_nan=False
                ),

                "evidence_refs_json": json.dumps(
                    evidence_refs,
                    ensure_ascii=False,
                    separators=(",", ":"),
                    allow_nan=False
                ),

                "rationale": rationale
            }

            rows.append(row)

        except Exception as exc:
            errors.append({
                "case_id": request["case_id"],
                "error": repr(exc)
            })

    if errors:
        print("ERRORS:", len(errors))

        for error in errors[:20]:
            print(error)

        raise RuntimeError(
            "Output generation stopped. Fix errors before writing CSV."
        )

    output_path = ROOT / "output.csv"

    with output_path.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=columns,
            lineterminator="\n"
        )

        writer.writeheader()
        writer.writerows(rows)

    print("Output saved:", output_path)
    print("Rows generated:", len(rows))
    print("Errors:", len(errors))

    return output_path


def main():
    data = load_inputs()

    print("Loaded requests:", len(data["requests"]))
    print("Loaded campaign briefs:", len(data["briefs"]))

    results = []
    errors = []

    for index, (_, request) in enumerate(
        data["requests"].iterrows(),
        start=1
    ):
        try:
            result = process_case(request, data["tables"])
            results.append(result)

        except Exception as exc:
            errors.append({
                "case_id": request["case_id"],
                "error": repr(exc)
            })

        if index % 50 == 0:
            print(f"Processed {index}/500 requests")

    print("\n========== INTEGRATION SUMMARY ==========")
    print("Total requests:", len(data["requests"]))
    print("Successful:", len(results))
    print("Failed:", len(errors))

    if errors:
        print("\n========== ERRORS ==========")

        for error in errors[:20]:
            print(error)

    print("\n========== SAMPLE RESULTS ==========")

    for result in results[:3]:
        allocation = result["allocation"]

        print(
            result["case_id"],
            "| Allocations:",
            len(allocation.get("allocations", [])),
            "| Unallocated:",
            allocation.get("unallocated_budget_usd")
        )

    print("\n========== CASE 36 DECISION METRICS ==========")

    case36_results = [
        result for result in results
        if result["case_id"] == "case_36"
    ]

    if case36_results:
        print(
            json.dumps(
                case36_results[0]["decision_metrics"],
                indent=2,
                default=str
            )
        )


if __name__ == "__main__":
    generate_output()