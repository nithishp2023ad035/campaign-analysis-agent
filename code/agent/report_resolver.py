import pandas as pd


def resolve_primary_outcome(reports, delivery_id, success_event, as_of):
    """
    Resolve the latest valid primary outcome report available by as_of.

    Rules:
    1. Match exact delivery_id and success_event.
    2. Accept outcome-stage records only.
    3. Exclude operational dashboard exports.
    4. Exclude reports published after as_of.
    5. Use the latest available report.
    6. Never interpret a pending or missing count as zero.
    """

    as_of = pd.Timestamp(as_of)

    matching = reports[
        (reports["delivery_id"] == delivery_id) &
        (reports["event"] == success_event)
    ].copy()

    if matching.empty:
        return {
            "value": None,
            "status": "unavailable",
            "reason": "No matching outcome report."
        }

    # Only qualifying outcome-stage records are valid.
    if "stage" in matching.columns:
        matching = matching[
            matching["stage"].astype(str).str.lower() == "outcome"
        ].copy()

    if matching.empty:
        return {
            "value": None,
            "status": "unavailable",
            "reason": "No qualifying outcome-stage report."
        }

    matching["reported_on"] = pd.to_datetime(
        matching["reported_on"]
    )

    matching = matching[
        matching["reported_on"] <= as_of
    ].copy()

    if matching.empty:
        return {
            "value": None,
            "status": "unavailable",
            "reason": "No report available by as_of date."
        }

    definitions = (
        matching["measurement_definition"]
        .fillna("")
        .astype(str)
        .str.lower()
    )

    matching = matching[
        ~definitions.str.contains("operational dashboard", regex=False)
    ].copy()

    if matching.empty:
        return {
            "value": None,
            "status": "unavailable",
            "reason": "Only operational dashboard evidence exists."
        }

    matching = matching.sort_values(
        "reported_on",
        ascending=False
    )

    selected = matching.iloc[0]

    raw_definition = selected["measurement_definition"]

    if pd.isna(raw_definition):
        definition = (
            "Reported outcome count; no additional definition provided."
        )
    else:
        definition = str(raw_definition).strip()

    count = selected["count"]

    base_result = {
        "report_id": selected["report_id"],
        "value": None,
        "report_date": str(selected["reported_on"].date()),
        "reason": definition or "No additional definition."
    }

    if pd.isna(count):
        base_result["status"] = "pending"
        base_result["reason"] = (
            definition or "Latest report has no finalized count."
        )
        return base_result

    definition_lower = definition.lower()

    if any(term in definition_lower for term in [
        "qualification review still open",
        "provisional",
        "migration reconciliation pending",
        "awaiting reconciliation",
        "not finalized"
    ]):
        base_result["status"] = "pending"
        return base_result

    if any(term in definition_lower for term in [
        "partial export",
        "final day is incomplete",
        "partial window",
        "incomplete reporting window"
    ]):
        base_result["value"] = float(count)
        base_result["status"] = "partial_window"
        return base_result

    base_result["value"] = float(count)
    base_result["status"] = "confirmed"

    return base_result


def resolve_secondary_metric(reports, delivery_id, metric, as_of):
    """
    Resolve the latest valid secondary outcome-stage report available by as_of.
    """

    as_of = pd.Timestamp(as_of)

    matching = reports[
        (reports["delivery_id"] == delivery_id) &
        (reports["metric"] == metric)
    ].copy()

    if matching.empty:
        return {
            "value": None,
            "status": "unavailable",
            "reason": "No matching secondary report."
        }

    if "stage" in matching.columns:
        matching = matching[
            matching["stage"].astype(str).str.lower() == "outcome"
        ].copy()

    if matching.empty:
        return {
            "value": None,
            "status": "unavailable",
            "reason": "No qualifying outcome-stage secondary report."
        }

    matching["reported_on"] = pd.to_datetime(
        matching["reported_on"]
    )

    matching = matching[
        matching["reported_on"] <= as_of
    ].copy()

    if matching.empty:
        return {
            "value": None,
            "status": "unavailable",
            "reason": "No report available by as_of date."
        }

    matching = matching.sort_values(
        "reported_on",
        ascending=False
    )

    selected = matching.iloc[0]

    numerator = selected["numerator"]
    denominator = selected["denominator"]

    if pd.isna(numerator):
        return {
            "report_id": selected["report_id"],
            "value": None,
            "status": "pending",
            "report_date": str(selected["reported_on"].date()),
            "reason": "Latest report has no finalized numerator."
        }

    if pd.isna(denominator) or denominator == 0:
        return {
            "report_id": selected["report_id"],
            "value": None,
            "status": "unavailable",
            "report_date": str(selected["reported_on"].date()),
            "reason": "Invalid or zero denominator."
        }

    rate = float(numerator) / float(denominator) * 100

    return {
        "report_id": selected["report_id"],
        "value": round(rate, 4),
        "status": "confirmed",
        "report_date": str(selected["reported_on"].date()),
        "numerator": float(numerator),
        "denominator": float(denominator),
        "window_days": (
            int(selected["window_days"])
            if pd.notna(selected["window_days"])
            else None
        )
    }
