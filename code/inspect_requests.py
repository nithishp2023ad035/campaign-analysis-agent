import sqlite3
import pandas as pd

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = BASE_DIR / "dataset"

# ---------------------------------
# 1. Inspect eligibility values
# ---------------------------------

db_path = DATASET_DIR / "case_scopes.sqlite"

connection = sqlite3.connect(db_path)

print("\n========== SCOPE ELIGIBILITY ==========\n")

query = """
SELECT
    eligible,
    COUNT(*) AS total
FROM case_scopes
GROUP BY eligible
"""

df = pd.read_sql_query(query, connection)

print(df)

# ---------------------------------
# 2. Inspect NULL eligibility
# ---------------------------------

print("\n========== NULL ELIGIBILITY ==========\n")

query = """
SELECT *
FROM case_scopes
WHERE eligible IS NULL
"""

null_df = pd.read_sql_query(query, connection)

print(null_df)

print("NULL COUNT:", len(null_df))

connection.close()

# ---------------------------------
# 3. Inspect marketing requests
# ---------------------------------

print("\n========== MARKETING REQUESTS ==========\n")

csv_path = DATASET_DIR / "marketing_requests.csv"

requests = pd.read_csv(csv_path)

print("Total requests:", len(requests))

print("\nColumns:")

for column in requests.columns:
    print("-", column)

print("\nFirst 5 requests:")

print(requests.head().to_string(index=False))

print("\nMissing values:")

print(requests.isnull().sum())

print("\nUnique case IDs:", requests["case_id"].nunique())

# ---------------------------------
# 4. Inspect campaign briefs
# ---------------------------------

print("\n========== CAMPAIGN BRIEFS ==========\n")

brief_dir = DATASET_DIR / "campaign_briefs"

brief_files = list(brief_dir.glob("*.md"))

print("Total campaign briefs:", len(brief_files))

for file in sorted(brief_files):

    print("-", file.name)

print("\nINSPECTION COMPLETED")