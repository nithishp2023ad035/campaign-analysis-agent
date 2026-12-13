def analyze_comparisons(creative_evidence, performance_analysis, request):
    """
    Connect completed A/B arms to performance and creative evidence.

    Separates verified creative differences from differences in
    reported video measurement windows.
    """

    if hasattr(request, "to_dict"):
        request = request.to_dict()

    performance_by_delivery = {
        item["delivery_id"]: item
        for item in performance_analysis.get("deliveries", [])
    }

    creative_by_ad = {
        item["ad_variant_id"]: item
        for item in creative_evidence.get("creatives", [])
    }

    segments_by_delivery = {}

    for segment in creative_evidence.get("video_insights", []):
        segments_by_delivery.setdefault(
            segment["delivery_id"], []
        ).append(segment)

    analyzed_comparisons = []

    for comparison in creative_evidence.get(
        "completed_comparisons", []
    ):

        analyzed_arms = []
        arm_creatives = []
        arm_segments = []

        for arm in comparison.get("arms", []):

            delivery_id = arm["delivery_id"]
            ad_id = arm["ad_variant_id"]

            performance = performance_by_delivery.get(delivery_id)
            creative = creative_by_ad.get(ad_id, {})
            segments = segments_by_delivery.get(delivery_id, [])

            arm_creatives.append(creative)
            arm_segments.append(segments)

            if performance is None:
                analyzed_arms.append({
                    **arm,
                    "performance_status": "unavailable",
                    "creative": creative,
                    "video_segments": segments,
                    "finding": "No matching performance record was found."
                })
                continue

            primary = performance.get("primary_outcome", {})
            secondary = performance.get("secondary_metric", {})

            primary_status = primary.get("status", "unavailable")
            primary_value = primary.get("value")

            secondary_status = secondary.get("status", "unavailable")
            secondary_value = secondary.get("value")

            spend = performance.get("spend_usd")
            cost_per_outcome = performance.get(
                "cost_per_outcome_usd"
            )

            meets_limit = performance.get(
                "secondary_meets_limit"
            )

            if (
                primary_status == "confirmed"
                and secondary_status == "confirmed"
            ):
                performance_status = "analyzed"

            elif (
                primary_status in ("pending", "partial_window")
                or secondary_status in ("pending", "partial_window")
            ):
                performance_status = "pending"

            else:
                performance_status = "partial"

            finding = {
                "primary_metric": request.get("success_event"),
                "primary_status": primary_status,
                "confirmed_outcomes": primary_value,
                "historical_spend_usd": spend,
                "cost_per_outcome_usd": cost_per_outcome,
                "secondary_metric": request.get("secondary_metric"),
                "secondary_status": secondary_status,
                "secondary_value": secondary_value,
                "secondary_operator": request.get(
                    "secondary_operator"
                ),
                "secondary_limit": request.get(
                    "secondary_limit_pct"
                ),
                "secondary_meets_limit": meets_limit,
                "video_measurement_segments": [
                    {
                        "start_ms": segment["segment_start_ms"],
                        "end_ms": segment["segment_end_ms"],
                        "cta_clicks_per_100_starts":
                            segment.get("cta_clicks_per_100_starts")
                    }
                    for segment in segments
                ]
            }

            analyzed_arms.append({
                **arm,
                "performance_status": performance_status,
                "creative": creative,
                "video_segments": segments,
                "finding": finding
            })

        # Compare catalog fields across the arms.
        catalog_fields = ["ad_copy", "cta", "media_paths"]

        catalog_differences = []

        for field in catalog_fields:
            values = [
                creative.get(field)
                for creative in arm_creatives
            ]

            if values and any(
                value != values[0] for value in values[1:]
            ):
                catalog_differences.append(field)

        # Report measured windows separately from verified treatments.
        measurement_windows = []

        for arm, segments in zip(
            comparison.get("arms", []),
            arm_segments
        ):
            windows = [
                (
                    segment["segment_start_ms"],
                    segment["segment_end_ms"]
                )
                for segment in segments
            ]

            measurement_windows.append({
                "arm_id": arm["arm_id"],
                "delivery_id": arm["delivery_id"],
                "windows": windows
            })

        varied = []

        if catalog_differences:
            varied.append(
                "Verified catalog differences: "
                + ", ".join(catalog_differences)
            )
        else:
            varied.append(
                "No difference in catalog copy, CTA, or media asset "
                "was identified between the arms."
            )

        if measurement_windows:
            varied.append(
                "Reported video measurement windows: "
                + str(measurement_windows)
            )

        varied.append(
            "The actual randomized creative treatment cannot be "
            "confirmed from the available catalog and measurement "
            "records."
        )

        analyzed_comparisons.append({
            "status": comparison.get("status", "analyzed"),
            "comparison_id": comparison["comparison_id"],
            "varied": varied,
            "held_fixed": comparison.get("held_fixed", []),
            "arms": analyzed_arms
        })

    return {
        "case_id": creative_evidence.get("case_id"),
        "as_of": creative_evidence.get("as_of"),
        "completed_comparisons": analyzed_comparisons
    }