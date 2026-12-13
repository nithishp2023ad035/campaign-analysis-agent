import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"

DB_FILES = {
    "scopes": "case_scopes.sqlite",
    "ads": "ads.sqlite",
    "delivery": "delivery_report.sqlite",
    "outcomes": "outcome_reports.sqlite",
    "secondary": "secondary_reports.sqlite",
    "limits": "ad_limits.sqlite",
    "ab_tests": "ab_tests.sqlite",
    "video": "video_segment_metrics.sqlite"
}

connection = sqlite3.connect(":memory:")

# Attach all databases
for alias, filename in DB_FILES.items():

    db_path = DATASET_DIR / filename

    if not db_path.exists():
        raise FileNotFoundError(db_path)

    connection.execute(
        f"ATTACH DATABASE ? AS {alias}",
        (str(db_path),)
    )

print("=" * 75)
print("DATABASE RELATIONSHIP VALIDATION")
print("=" * 75)


def check_count(description, query):

    result = connection.execute(query).fetchone()[0]

    print(f"{description}: {result}")


# 1. Scope relationships
print("\n1. SCOPE VALIDATION")

check_count(
    "Total scopes",
    "SELECT COUNT(*) FROM scopes.case_scopes"
)

check_count(
    "Eligible scopes",
    "SELECT COUNT(*) FROM scopes.case_scopes WHERE eligible = 1"
)

check_count(
    "Ineligible scopes",
    "SELECT COUNT(*) FROM scopes.case_scopes WHERE eligible = 0"
)

# 2. Delivery relationships
print("\n2. DELIVERY VALIDATION")

check_count(
    "Deliveries without matching scope",
    """
    SELECT COUNT(*)
    FROM delivery.delivery_report d
    LEFT JOIN scopes.case_scopes s
    ON d.scope_id = s.scope_id
    WHERE s.scope_id IS NULL
    """
)

check_count(
    "Deliveries without matching ad",
    """
    SELECT COUNT(*)
    FROM delivery.delivery_report d
    LEFT JOIN ads.ads a
    ON d.ad_id = a.ad_id
    WHERE a.ad_id IS NULL
    """
)

# 3. Outcome relationships
print("\n3. OUTCOME VALIDATION")

check_count(
    "Outcomes without matching delivery",
    """
    SELECT COUNT(*)
    FROM outcomes.outcome_reports o
    LEFT JOIN delivery.delivery_report d
    ON o.delivery_id = d.delivery_id
    WHERE d.delivery_id IS NULL
    """
)

# 4. Secondary relationships
print("\n4. SECONDARY METRIC VALIDATION")

check_count(
    "Secondary reports without delivery",
    """
    SELECT COUNT(*)
    FROM secondary.secondary_reports s
    LEFT JOIN delivery.delivery_report d
    ON s.delivery_id = d.delivery_id
    WHERE d.delivery_id IS NULL
    """
)

# 5. Ad limit relationships
print("\n5. AD LIMIT VALIDATION")

check_count(
    "Ad limits without matching scope",
    """
    SELECT COUNT(*)
    FROM limits.ad_limits l
    LEFT JOIN scopes.case_scopes s
    ON l.scope_id = s.scope_id
    WHERE s.scope_id IS NULL
    """
)

check_count(
    "Ad limits without matching ad",
    """
    SELECT COUNT(*)
    FROM limits.ad_limits l
    LEFT JOIN ads.ads a
    ON l.ad_id = a.ad_id
    WHERE a.ad_id IS NULL
    """
)

# 6. A/B test relationships
print("\n6. A/B TEST VALIDATION")

check_count(
    "A/B tests without matching delivery",
    """
    SELECT COUNT(*)
    FROM ab_tests.ab_tests a
    LEFT JOIN delivery.delivery_report d
    ON a.delivery_id = d.delivery_id
    WHERE d.delivery_id IS NULL
    """
)

# 7. Video relationships
print("\n7. VIDEO VALIDATION")

check_count(
    "Video records without matching delivery",
    """
    SELECT COUNT(*)
    FROM video.video_segment_metrics v
    LEFT JOIN delivery.delivery_report d
    ON v.delivery_id = d.delivery_id
    WHERE d.delivery_id IS NULL
    """
)

# 8. Campaign distribution
print("\n8. CAMPAIGN DISTRIBUTION")

rows = connection.execute("""
    SELECT campaign_id, COUNT(*)
    FROM ads.ads
    GROUP BY campaign_id
    ORDER BY campaign_id
""").fetchall()

for row in rows:
    print(row)

print("\nVALIDATION COMPLETED.")

connection.close()