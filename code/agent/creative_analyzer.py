import pandas as pd
import re

def extract_change_description(text):
    text = str(text).strip()

    match = re.search(
        r"((?:The attachment|The product image|The image|The copy|The headline|The CTA|The call to action)\s+changed\b.*?)(?:\s*\"|$)",
        text,
        re.IGNORECASE
    )

    if match:
        return " ".join(match.group(1).split()).rstrip(" .")

    return " ".join(text.split())

def analyze_creative_evidence(
    request,
    deliveries,
    ab_tests,
    video_segments,
    ads
):
    """
    Retrieve completed creative comparisons and video engagement
    evidence available by the request's as_of date.

    Does not infer conversion performance from video engagement.
    """

    cutoff = pd.Timestamp(request["as_of"])

    # Only deliveries belonging to this request and available by cutoff.
    eligible_deliveries = deliveries.copy()

    eligible_deliveries["delivery_date"] = pd.to_datetime(
        eligible_deliveries["delivery_date"]
    )

    eligible_deliveries = eligible_deliveries[
        eligible_deliveries["delivery_date"] <= cutoff
    ]

    delivery_ids = set(eligible_deliveries["delivery_id"])

    # ---------------------------------------------------------
    # COMPLETED A/B COMPARISONS
    # ---------------------------------------------------------

    tests = ab_tests[
        ab_tests["delivery_id"].isin(delivery_ids)
    ].copy()

    tests["reported_on"] = pd.to_datetime(tests["reported_on"])

    tests = tests[tests["reported_on"] <= cutoff]

    comparisons = []

    for comparison_id, group in tests.groupby("comparison_id"):

        arms = []

        for _, row in group.iterrows():

            delivery = eligible_deliveries[
                eligible_deliveries["delivery_id"] == row["delivery_id"]
            ]

            if delivery.empty:
                continue

            delivery = delivery.iloc[0]

            arms.append({
                "arm_id": row["arm_id"],
                "delivery_id": row["delivery_id"],
                "ad_variant_id": delivery["ad_id"],
                "assignment_method": row["assignment_method"],
                "changed_element": row["changed_element"],
                "reported_on": row["reported_on"].strftime("%Y-%m-%d")
            })

        if not arms:
            continue

        varied = sorted(set(
            extract_change_description(arm["changed_element"])
            for arm in arms
        ))

        held_fixed_values = []

        for value in group["held_fixed"].dropna().astype(str):

            # Remove arm-specific details such as:
            # "The Starbucks control ran on Facebook feed..."
            normalized = re.split(
                r"\.\s+The\s+.+?\s+(?:control|treatment)\s+ran\b",
                value,
                maxsplit=1,
                flags=re.IGNORECASE
            )[0].strip()

            # Normalize inconsistent spacing
            normalized = re.sub(
                r"^Both\s+arms\s*shared\b",
                "Both arms shared",
                normalized,
                flags=re.IGNORECASE
            )

            if normalized:
                held_fixed_values.append(normalized)

        held_fixed = sorted(set(held_fixed_values))

        comparisons.append({
            "status": "analyzed",
            "comparison_id": comparison_id,
            "arms": arms,
            "varied": varied,
            "held_fixed": held_fixed
        })

    # ---------------------------------------------------------
    # VIDEO SEGMENT ENGAGEMENT
    # ---------------------------------------------------------

    segments = video_segments[
        video_segments["delivery_id"].isin(delivery_ids)
    ].copy()

    segments["reported_on"] = pd.to_datetime(
        segments["reported_on"]
    )

    segments = segments[segments["reported_on"] <= cutoff]

    video_insights = []

    for _, row in segments.iterrows():

        starts = row["playbacks_at_start"]
        clicks = row["cta_clicks"]

        if pd.isna(starts) or starts <= 0 or pd.isna(clicks):
            rate = None
        else:
            rate = round(float(clicks) / float(starts) * 100, 4)

        delivery = eligible_deliveries[
            eligible_deliveries["delivery_id"] == row["delivery_id"]
        ]

        ad_id = (
            delivery.iloc[0]["ad_id"]
            if not delivery.empty else None
        )

        video_insights.append({
            "segment_report_id": row["segment_report_id"],
            "delivery_id": row["delivery_id"],
            "ad_variant_id": ad_id,
            "segment_start_ms": int(row["segment_start_ms"]),
            "segment_end_ms": int(row["segment_end_ms"]),
            "playbacks_at_start": (
                int(starts) if pd.notna(starts) else None
            ),
            "playbacks_at_end": (
                int(row["playbacks_at_end"])
                if pd.notna(row["playbacks_at_end"]) else None
            ),
            "cta_clicks": (
                int(clicks) if pd.notna(clicks) else None
            ),
            "cta_clicks_per_100_starts": rate,
            "reported_on": row["reported_on"].strftime("%Y-%m-%d"),
            "interpretation": (
                "Engagement indicator only; not a confirmed conversion rate."
            )
        })

    # ---------------------------------------------------------
    # CREATIVE ASSET REFERENCES
    # ---------------------------------------------------------

    creative_ids = set(eligible_deliveries["ad_id"])

    creative_records = ads[
        ads["ad_id"].isin(creative_ids)
    ]

    creatives = []

    for _, row in creative_records.iterrows():

        raw_path = row.get("media_path")

        paths = []

        if isinstance(raw_path, str):
            paths = [
                item.strip()
                for item in raw_path.splitlines()
                if item.strip()
            ]

        creatives.append({
            "ad_variant_id": row["ad_id"],
            "ad_source": row["ad_source"],
            "brand": row["brand"],
            "ad_copy": row["ad_copy"],
            "cta": row["cta"],
            "media_paths": paths
        })

    return {
        "case_id": request["case_id"],
        "as_of": request["as_of"],
        "completed_comparisons": comparisons,
        "video_insights": video_insights,
        "creatives": creatives
    }
