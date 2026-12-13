import sys
sys.path.insert(0, "code")

from main import load_inputs
from agent.creative_eligibility import evaluate_delivery_creative_eligibility

data = load_inputs()
tables = data["tables"]

for case_id in ["case_249", "case_394"]:
    request = data["requests"].loc[
        data["requests"]["case_id"] == case_id
    ].iloc[0]

    scope_ids = tables["scopes"].loc[
        tables["scopes"]["case_id"] == case_id,
        "scope_id"
    ].tolist()

    deliveries = tables["deliveries"].loc[
        tables["deliveries"]["scope_id"].isin(scope_ids)
    ]

    print(f"\n{'=' * 60}")
    print("CASE:", case_id)

    for _, delivery in deliveries.iterrows():
        result = evaluate_delivery_creative_eligibility(
            tables["limits"],
            delivery["scope_id"],
            delivery["ad_id"],
            delivery["delivery_id"],
            request["as_of"],
            tables["video_segments"],
            tables["ads"]
        )

        print("\nDELIVERY:", delivery["delivery_id"])
        print("AD:", delivery["ad_id"])
        print("RESULT:", result["eligibility_status"])
        print("DURATION:", result["played_duration_ms"])
        print("REASON:", result["reason"])
