
import duckdb
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATABASE_PATH = (
    PROJECT_ROOT
    / "data"
    / "warehouse"
    / "aas_warehouse.duckdb"
)

# Connect to existing warehouse
connection = duckdb.connect(str(DATABASE_PATH), read_only=True)

print("\nDUCKDB WAREHOUSE VERIFICATION")
print("-" * 50)

# Check 1: List all tables
tables = connection.execute("SHOW TABLES").fetchall()

print(f"\nTotal tables: {len(tables)}")

# Check 2: Verify total records
total_records = 0

for table in tables:
    table_name = table[0]

    count = connection.execute(
        f'SELECT COUNT(*) FROM "{table_name}"'
    ).fetchone()[0]

    total_records += count

print(f"Total records: {total_records}")

# Check 3: Inspect employee data
print("\nEMPLOYEE DATA")
print("-" * 50)

employees = connection.execute("""
    SELECT
        employee_id,
        employee_name,
        department,
        current_role
    FROM employee_role_employees
    ORDER BY employee_id
""").fetchdf()

print(employees.to_string(index=False))

# Check 4: Employee count by department
print("\nEMPLOYEES BY DEPARTMENT")
print("-" * 50)

department_summary = connection.execute("""
    SELECT
        department,
        COUNT(*) AS employee_count
    FROM employee_role_employees
    GROUP BY department
    ORDER BY department
""").fetchdf()

print(department_summary.to_string(index=False))

# Final status
print("\nVERIFICATION SUMMARY")
print("-" * 50)

if len(tables) == 20 and total_records == 102:
    print("WAREHOUSE VERIFICATION: SUCCESS")
else:
    print("WAREHOUSE VERIFICATION: REVIEW REQUIRED")

connection.close()
