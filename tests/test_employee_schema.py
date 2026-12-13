
import json
import sys
import argparse
from pathlib import Path
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from validation.schemas_checks import EmployeeSchema

EMPLOYEE_FILE = (
    PROJECT_ROOT
    / "data"
    / "bronze"
    / "employee_role"
    / "employees.json"
)

# Optional detailed reporting
parser = argparse.ArgumentParser()
parser.add_argument(
    "--detailed",
    action="store_true",
    help="Display individual record validation results"
)
args = parser.parse_args()

with open(EMPLOYEE_FILE, "r", encoding="utf-8-sig") as file:
    employees = json.load(file)

total_records = len(employees)
valid_records = 0
invalid_records = 0
validation_errors = []

for employee in employees:
    try:
        EmployeeSchema.model_validate(employee)
        valid_records += 1

        if args.detailed:
            print(f"PASS: {employee.get('employee_id', 'UNKNOWN')}")

    except ValidationError as error:
        invalid_records += 1

        validation_errors.append({
            "employee_id": employee.get("employee_id", "UNKNOWN"),
            "errors": error.errors()
        })

        if args.detailed:
            print(f"FAIL: {employee.get('employee_id', 'UNKNOWN')}")

print("\nEMPLOYEE SCHEMA VALIDATION")
print("---------------------------------------------")
print(f"Total records processed: {total_records}")
print(f"Valid records: {valid_records}")
print(f"Invalid records: {invalid_records}")

if validation_errors:
    print("\nVALIDATION ERRORS")
    print("---------------------------------------------")

    for record in validation_errors:
        for error in record["errors"]:
            field = ".".join(str(item) for item in error["loc"])
            print(f"Record {record['employee_id']} | {field}: {error['msg']}")

print("\nValidation status:", 
      "SUCCESS" if invalid_records == 0 else "FAILED")
