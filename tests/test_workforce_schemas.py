import json
import sys
from pathlib import Path
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from validation.schemas_checks import (
    EmployeeScheduleSchema,
    LeaveRecordSchema,
    WorkloadEventSchema
)

BRONZE_DIRECTORY = PROJECT_ROOT / "data" / "bronze" / "workforce"
DATASETS = [
    ("employee_schedules.json", EmployeeScheduleSchema),
    ("leave_records.json", LeaveRecordSchema),
    ("workload_events.json", WorkloadEventSchema)
]

all_valid = True
print("\nWORKFORCE SCHEMA VALIDATION")
print("=============================================")

for file_name, schema in DATASETS:
    with open(BRONZE_DIRECTORY / file_name, "r", encoding="utf-8-sig") as file:
        records = json.load(file)

    valid_count = 0
    invalid_count = 0

    for record in records:
        try:
            schema.model_validate(record)
            valid_count += 1
        except ValidationError:
            invalid_count += 1

    if invalid_count:
        all_valid = False

    print(f"\nDataset: {file_name}")
    print(f"Total records: {len(records)}")
    print(f"Valid records: {valid_count}")
    print(f"Invalid records: {invalid_count}")

# Negative tests: invalid date range and invalid working hours.
schedule = json.load(open(
    BRONZE_DIRECTORY / "employee_schedules.json",
    "r", encoding="utf-8-sig"
))[0]
schedule_bad_hours = dict(schedule)
schedule_bad_hours["working_hours_per_day"] = 25

leave = json.load(open(
    BRONZE_DIRECTORY / "leave_records.json",
    "r", encoding="utf-8-sig"
))[0]
leave_bad_dates = dict(leave)
leave_bad_dates["start_date"] = "2026-12-23"
leave_bad_dates["end_date"] = "2026-12-20"

try:
    EmployeeScheduleSchema.model_validate(schedule_bad_hours)
    invalid_hours_rejected = False
except ValidationError:
    invalid_hours_rejected = True

try:
    LeaveRecordSchema.model_validate(leave_bad_dates)
    invalid_leave_dates_rejected = False
except ValidationError:
    invalid_leave_dates_rejected = True

print("\nNEGATIVE VALIDATION TESTS")
print("---------------------------------------------")
print("Invalid working hours rejected:", "YES" if invalid_hours_rejected else "NO")
print("Invalid leave date range rejected:", "YES" if invalid_leave_dates_rejected else "NO")

success = all_valid and invalid_hours_rejected and invalid_leave_dates_rejected
print("\nWORKFORCE SCHEMA TEST STATUS")
print("---------------------------------------------")
print("SUCCESS" if success else "FAILED")
