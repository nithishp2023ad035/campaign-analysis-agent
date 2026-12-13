import sys
sys.path.insert(0, "code")

from main import load_inputs
from agent.performance_analyzer import analyze_case
from agent.allocation_engine import allocate_budget

data = load_inputs()
tables = data["tables"]

for case_id in ["case_249", "case_394"]:
    request = data["requests"].loc[
        data["requests"]["case_id"] == case_id
    ].iloc[0]

    eligible_scopes = tables["scopes"].loc[
        tables["scopes"]["scope_id"].isin(
            tables["scopes"].loc[
                tables["scopes"]["case_id"] == case_id,
                "scope_id"
            ]
        )
    ]

    scope_ids = eligible_scopes["scope_id"].tolist()

    deliveries = tables["deliveries"].loc[
        tables["deliveries"]["scope_id"].isin(scope_ids)
    ]

    performance = analyze_case(
        request,
        eligible_scopes,
        deliveries,
        tables["outcomes"],
        tables["secondary"]
    )

    allocation = allocate_budget(
        request,
        performance,
        eligible_scopes,
        tables["limits"],
        video_segments=tables["video_segments"],
        ads=tables["ads"]
    )

    print(f"\n{'=' * 55}")
    print("CASE:", case_id)
    print("ALLOCATIONS:", allocation.get("allocations"))
    print("UNALLOCATED:", allocation.get("unallocated_budget"))
    print("QUALIFIED CANDIDATES:")

    for candidate in allocation.get("qualified_candidates", []):
        print("\nAD:", candidate.get("ad_id"))

        for result in candidate.get("creative_eligibility", []):
            print(result)
