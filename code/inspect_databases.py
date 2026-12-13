import sqlite3
from pathlib import Path

# Locate dataset directory
BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = BASE_DIR / "dataset"

# Find all SQLite databases
database_files = list(DATASET_DIR.glob("*.sqlite"))

print("=" * 70)
print("HACKERRANK ORCHESTRATE - DATABASE INSPECTION")
print("=" * 70)

for database in database_files:

    print(f"\nDATABASE: {database.name}")
    print("-" * 70)

    connection = sqlite3.connect(database)
    cursor = connection.cursor()

    # Retrieve table names
    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'
    """)

    tables = cursor.fetchall()

    for (table_name,) in tables:

        print(f"\nTABLE: {table_name}")

        # Retrieve columns
        cursor.execute(
            f"PRAGMA table_info('{table_name}')"
        )

        columns = cursor.fetchall()

        for column in columns:
            print(
                f"  Column: {column[1]} | "
                f"Type: {column[2]} | "
                f"Primary Key: {column[5]}"
            )

        # Retrieve foreign keys
        cursor.execute(
            f"PRAGMA foreign_key_list('{table_name}')"
        )

        foreign_keys = cursor.fetchall()

        if foreign_keys:
            print("  Foreign Keys:")

            for fk in foreign_keys:
                print(f"    {fk}")

    connection.close()

print("\nDATABASE INSPECTION COMPLETED.")