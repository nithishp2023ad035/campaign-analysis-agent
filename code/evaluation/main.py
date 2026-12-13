import csv
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATASET = ROOT / "dataset"
OUTPUT = ROOT / "output.csv"
REPORT = Path(__file__).resolve().parent / "evaluation.md"

EXPECTED_COLUMNS = [
    "case_id",
    "allocations_json",
    "unallocated_budget_usd",
    "decision_metrics_json",
    "creative_recommendations_json",
    "comparisons_json",
    "evidence_refs_json",
    "rationale",
]

JSON_COLUMNS = [
    "allocations_json",
    "decision_metrics_json",
    "creative_recommendations_json",
    "comparisons_json",
    "evidence_refs_json",
]


def strict_json(value):
    def reject_constant(x):
        raise ValueError("Invalid JSON numeric constant: " + x)

    return json.loads(value, parse_constant=reject_constant)


def load_table(filename, table):
    con = sqlite3.connect(DATASET / filename)
    try:
        return pd.read_sql_query(f"SELECT * FROM {table}", con)
    finally:
        con.close()


def latest_limit(limits, scope_id, ad_id, as_of):
    matched = limits[
        (limits.scope_id == scope_id) &
        (limits.ad_id == ad_id)
    ].copy()

    if matched.empty:
        return None

    matched["effective_on"] = pd.to_datetime(matched["effective_on"])
    matched["reported_on"] = pd.to_datetime(matched["reported_on"])
    cutoff = pd.Timestamp(as_of)

    matched = matched[
        (matched.effective_on <= cutoff) &
        (matched.reported_on <= cutoff)
    ]

    if matched.empty:
        return None

    matched = matched.sort_values(
        ["effective_on", "reported_on"],
        ascending=[False, False]
    )
    return matched.iloc[0]


def evaluate():
    requests = pd.read_csv(DATASET / "marketing_requests.csv")
    scopes = load_table("case_scopes.sqlite", "case_scopes")
    limits = load_table("ad_limits.sqlite", "ad_limits")

    with OUTPUT.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        actual_columns = reader.fieldnames
        rows = list(reader)

    global_errors = []

    if actual_columns != EXPECTED_COLUMNS:
        global_errors.append(
            f"Header mismatch: expected {EXPECTED_COLUMNS}, got {actual_columns}"
        )

    request_ids = requests.case_id.astype(str).tolist()
    output_ids = [r.get("case_id", "") for r in rows]

    if len(rows) != len(requests):
        global_errors.append(
            f"Row count mismatch: output={len(rows)}, requests={len(requests)}"
        )

    if len(set(output_ids)) != len(output_ids):
        global_errors.append("Duplicate case IDs in output")

    missing = sorted(set(request_ids) - set(output_ids))
    unexpected = sorted(set(output_ids) - set(request_ids))

    if missing:
        global_errors.append(f"Missing case IDs: {missing[:10]}")
    if unexpected:
        global_errors.append(f"Unexpected case IDs: {unexpected[:10]}")

    request_map = {
        str(row["case_id"]): row
        for _, row in requests.iterrows()
    }

    scope_map = {
        str(row["scope_id"]): row
        for _, row in scopes.iterrows()
    }

    verdicts = []
    totals = defaultdict(int)

    for row in rows:
        case_id = row.get("case_id", "")
        errors = []
        warnings = []
        parsed = {}

        request = request_map.get(case_id)

        if request is None:
            errors.append("No matching scored request")
        else:
            for field in JSON_COLUMNS:
                try:
                    parsed[field] = strict_json(row[field])
                    if not isinstance(parsed[field], list):
                        errors.append(f"{field} must contain a JSON array")
                    elif any(not isinstance(x, dict) for x in parsed[field]):
                        errors.append(f"{field} must contain an array of objects")
                except Exception as exc:
                    errors.append(f"{field} invalid JSON: {exc}")

            try:
                budget = float(request["budget_usd"])
                unallocated = float(row["unallocated_budget_usd"])

                if unallocated < -0.005:
                    errors.append("Negative unallocated budget")

                allocations = parsed.get("allocations_json", [])
                total_allocated = 0.0
                scope_totals = defaultdict(float)
                ad_scope_totals = defaultdict(float)

                for index, item in enumerate(allocations):
                    label = f"Allocation {index + 1}"

                    ad_id = item.get("ad_variant_id")
                    scope_id = (item.get("scope") or {}).get("scope_id")
                    amount = item.get("allocation_usd")

                    if not ad_id or not scope_id:
                        errors.append(f"{label}: missing ad or scope ID")
                        continue

                    try:
                        amount = float(amount)
                    except (TypeError, ValueError):
                        errors.append(f"{label}: invalid allocation amount")
                        continue

                    if amount <= 0:
                        errors.append(f"{label}: amount must be positive")
                        continue

                    total_allocated += amount
                    scope_totals[scope_id] += amount
                    ad_scope_totals[(ad_id, scope_id)] += amount

                    scope = scope_map.get(scope_id)

                    if scope is None:
                        errors.append(f"{label}: unknown scope {scope_id}")
                        continue

                    if str(scope["case_id"]) != case_id:
                        errors.append(f"{label}: scope belongs to another case")

                    if int(scope["eligible"]) != 1:
                        errors.append(f"{label}: scope is not eligible")

                for scope_id, amount in scope_totals.items():
                    scope = scope_map.get(scope_id)
                    if scope is not None:
                        cap = float(scope["max_spend_usd"])
                        if amount > cap + 0.011:
                            errors.append(
                                f"Scope {scope_id}: ${amount:.2f} exceeds "
                                f"${cap:.2f} cap"
                            )

                for (ad_id, scope_id), amount in ad_scope_totals.items():
                    limit = latest_limit(
                        limits, scope_id, ad_id, request["as_of"]
                    )

                    if limit is None:
                        warnings.append(
                            f"{ad_id}/{scope_id}: no applicable ad-specific "
                            "limit at decision cutoff"
                        )
                    else:
                        cap = float(limit["max_spend_usd"])
                        if cap <= 0:
                            errors.append(
                                f"{ad_id}/{scope_id}: applicable ad limit is blocked"
                            )
                        elif amount > cap + 0.011:
                            errors.append(
                                f"{ad_id}/{scope_id}: ${amount:.2f} exceeds "
                                f"ad cap ${cap:.2f} ({limit['limit_id']})"
                            )

                if total_allocated > budget + 0.011:
                    errors.append(
                        f"Allocated ${total_allocated:.2f} exceeds "
                        f"budget ${budget:.2f}"
                    )

                if abs(total_allocated + unallocated - budget) > 0.021:
                    errors.append(
                        "Budget reconciliation failed: allocated plus "
                        "unallocated does not equal request budget"
                    )

            except Exception as exc:
                errors.append(f"Budget/allocation validation error: {exc}")

            if not row.get("rationale", "").strip():
                errors.append("Rationale is empty")

            # Validate decision metric structure.
            for item in parsed.get("decision_metrics_json", []):
                if not isinstance(item.get("scope"), dict):
                    errors.append("Decision metric has no scope object")
                    continue

                for metric_name in ("primary", "secondary"):
                    metric = item.get(metric_name)
                    if not isinstance(metric, dict):
                        errors.append(f"Decision metric missing {metric_name}")
                        continue

                    for key in ("name", "value", "unit", "status"):
                        if key not in metric:
                            errors.append(
                                f"{metric_name} metric missing {key}"
                            )

                    if metric.get("status") not in (
                        "confirmed", "pending", "unavailable",
                        "partial_window", "projected"
                    ):
                        errors.append(
                            f"{metric_name} has invalid status"
                        )

                secondary = item.get("secondary")
                if isinstance(secondary, dict):
                    for key in ("operator", "limit", "meets_limit"):
                        if key not in secondary:
                            errors.append(
                                f"Secondary metric missing {key}"
                            )

                    if secondary.get("operator") not in ("<=", ">="):
                        errors.append("Invalid secondary operator")

            # Validate comparison records.
            for item in parsed.get("comparisons_json", []):
                if item.get("status") not in ("analyzed", "proposed"):
                    errors.append("Comparison has invalid status")
                for key in ("arms", "varied", "held_fixed"):
                    if not isinstance(item.get(key), list):
                        errors.append(f"Comparison {key} must be a list")

            # Validate evidence references.
            for item in parsed.get("evidence_refs_json", []):
                if not item.get("source_id") or not item.get("detail"):
                    errors.append("Evidence reference missing source_id/detail")

        verdict = "PASS" if not errors else "FAIL"
        totals[verdict] += 1
        totals["warnings"] += len(warnings)

        verdicts.append({
            "case_id": case_id,
            "verdict": verdict,
            "errors": errors,
            "warnings": warnings,
        })

    lines = [
        "# Local Output Evaluation",
        "",
        "**Scope:** Structural, budget, eligible-scope and applicable ad-limit "
        "validation. This is not the official HackerRank evaluator and does "
        "not assess hidden scoring criteria or prove optimal marketing decisions.",
        "",
        f"- Requests: {len(requests)}",
        f"- Output rows: {len(rows)}",
        f"- PASS: {totals['PASS']}",
        f"- FAIL: {totals['FAIL']}",
        f"- Warnings: {totals['warnings']}",
        "",
        "## Global checks",
        "",
    ]

    if global_errors:
        lines.extend(f"- FAIL: {x}" for x in global_errors)
    else:
        lines.append("- PASS: output header, row count and case ID coverage")

    lines.extend(["", "## Per-case verdicts", ""])

    for item in verdicts:
        lines.append(f"### {item['case_id']} — {item['verdict']}")

        if item["errors"]:
            lines.extend(f"- Error: {x}" for x in item["errors"])
        else:
            lines.append(
                "- Checks passed: JSON structure, budget reconciliation, "
                "scope eligibility and applicable spending caps."
            )

        for warning in item["warnings"]:
            lines.append(f"- Warning: {warning}")

        lines.append("")

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")

    print("Evaluation report:", REPORT)
    print("Requests:", len(requests))
    print("Output rows:", len(rows))
    print("PASS:", totals["PASS"])
    print("FAIL:", totals["FAIL"])
    print("Warnings:", totals["warnings"])
    print("Global errors:", len(global_errors))

    for error in global_errors:
        print("GLOBAL ERROR:", error)


if __name__ == "__main__":
    evaluate()
