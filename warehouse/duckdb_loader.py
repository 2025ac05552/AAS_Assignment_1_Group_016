
import json
import re
import duckdb
import pandas as pd
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SILVER_ROOT = PROJECT_ROOT / "data" / "silver"
DATABASE_PATH = PROJECT_ROOT / "data" / "warehouse" / "aas_warehouse.duckdb"

# Create warehouse directory if it does not exist
DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

print("\nDUCKDB WAREHOUSE LOADING")
print("-" * 50)

# Connect to DuckDB
connection = duckdb.connect(str(DATABASE_PATH))

total_records = 0
total_tables = 0

# Process each Silver category
for category_folder in sorted(SILVER_ROOT.iterdir()):

    if not category_folder.is_dir():
        continue

    category = category_folder.name

    for json_file in sorted(category_folder.glob("*.json")):

        # Read Silver JSON data
        with open(json_file, "r", encoding="utf-8-sig") as file:
            records = json.load(file)

        if not isinstance(records, list):
            print(f"SKIPPED: {json_file.name} - Expected a JSON list")
            continue

        # Generate a safe table name
        table_name = re.sub(
            r"[^a-zA-Z0-9_]",
            "_",
            f"{category}_{json_file.stem}"
        ).lower()

        # Handle empty datasets
        if len(records) == 0:

            connection.execute(
                f'DROP TABLE IF EXISTS "{table_name}"'
            )

            connection.execute(
                f'CREATE TABLE "{table_name}" (record_json JSON)'
            )

            print(
                f"LOADED: {table_name:<40} "
                f"Records: 0 (empty dataset)"
            )

        else:
            # Convert records to a DataFrame
            dataframe = pd.DataFrame(records)

            # Register DataFrame with DuckDB
            connection.register("silver_dataframe", dataframe)

            # Create or replace warehouse table
            connection.execute(
                f'CREATE OR REPLACE TABLE "{table_name}" AS '
                f'SELECT * FROM silver_dataframe'
            )

            connection.unregister("silver_dataframe")

            record_count = len(records)
            total_records += record_count

            print(
                f"LOADED: {table_name:<40} "
                f"Records: {record_count}"
            )

        total_tables += 1

# Warehouse summary
print("\nWAREHOUSE LOADING SUMMARY")
print("-" * 50)
print(f"Tables created: {total_tables}")
print(f"Total records loaded: {total_records}")

# Verify database tables
print("\nTABLE VERIFICATION")
print("-" * 50)

tables = connection.execute("SHOW TABLES").fetchall()

for table in tables:
    table_name = table[0]

    count = connection.execute(
        f'SELECT COUNT(*) FROM "{table_name}"'
    ).fetchone()[0]

    print(f"{table_name:<40} {count} records")

connection.close()

print("\nDUCKDB WAREHOUSE LOADING: SUCCESS")
print(f"Database location: {DATABASE_PATH}")
