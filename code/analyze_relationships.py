import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"

database_map = {
    "case_scopes": "case_scopes.sqlite",
    "ads": "ads.sqlite",
    "delivery": "delivery_report.sqlite",
    "outcomes": "outcome_reports.sqlite",
    "secondary": "secondary_reports.sqlite",
    "limits": "ad_limits.sqlite",
    "ab_tests": "ab_tests.sqlite",
    "video": "video_segment_metrics.sqlite"
}


def inspect_table(database_name, table_name):

    database_path = DATASET_DIR / database_name

    connection = sqlite3.connect(database_path)

    cursor = connection.cursor()

    print("\n" + "=" * 75)
    print(f"DATABASE: {database_name}")
    print(f"TABLE: {table_name}")
    print("=" * 75)

    # Count records
    cursor.execute(
        f"SELECT COUNT(*) FROM {table_name}"
    )

    print("Total records:", cursor.fetchone()[0])

    # Display sample records
    cursor.execute(
        f"SELECT * FROM {table_name} LIMIT 5"
    )

    rows = cursor.fetchall()

    columns = [
        description[0]
        for description in cursor.description
    ]

    print("\nColumns:", columns)

    for row in rows:
        print(row)

    connection.close()


for key, database in database_map.items():

    table_names = {
        "case_scopes": "case_scopes",
        "ads": "ads",
        "delivery": "delivery_report",
        "outcomes": "outcome_reports",
        "secondary": "secondary_reports",
        "limits": "ad_limits",
        "ab_tests": "ab_tests",
        "video": "video_segment_metrics"
    }

    inspect_table(database, table_names[key])