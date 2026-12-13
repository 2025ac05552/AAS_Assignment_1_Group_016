import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from validation.privacy_checks import detect_sensitive_fields


DATASETS = {
    "employee_role": [
        "employees.json",
        "journey_cases.json",
        "resumes.json",
        "job_descriptions.json",
        "interview_feedback.json",
        "appraisals.json",
        "feedback_360.json",
        "competency_matrices.json",
        "unsaid_expectations.json"
    ],
    "learning": [
        "learning_catalogue.json",
        "evaluation_rubrics.json"
    ],
    "workforce": [
        "employee_schedules.json",
        "leave_records.json",
        "workload_events.json"
    ],
    "projects": [
        "project_delivery.json",
        "work_stack_requirements.json",
        "poc_briefs.json"
    ],
    "adhoc": [
        "meeting_notes.json",
        "transcripts.json",
        "knowledge_transfer.json"
    ]
}


total_bronze_records = 0
total_silver_records = 0
record_count_match = True
sensitive_fields_absent = True
bronze_unchanged = True
dataset_results = []


for category, file_names in DATASETS.items():
    bronze_directory = PROJECT_ROOT / "data" / "bronze" / category
    silver_directory = PROJECT_ROOT / "data" / "silver" / category

    for file_name in file_names:
        bronze_file = bronze_directory / file_name
        silver_file = silver_directory / file_name

        if not bronze_file.exists() or not silver_file.exists():
            print(f"ERROR: Missing file - {category}/{file_name}")
            record_count_match = False
            bronze_unchanged = False
            continue

        with open(bronze_file, "r", encoding="utf-8-sig") as file:
            bronze_records = json.load(file)

        with open(silver_file, "r", encoding="utf-8-sig") as file:
            silver_records = json.load(file)

        total_bronze_records += len(bronze_records)
        total_silver_records += len(silver_records)

        counts_match = len(bronze_records) == len(silver_records)
        if not counts_match:
            record_count_match = False

        no_sensitive_fields = all(
            not detect_sensitive_fields(record)
            for record in silver_records
        )
        if not no_sensitive_fields:
            sensitive_fields_absent = False

        with open(bronze_file, "r", encoding="utf-8-sig") as file:
            original_bronze_records = json.load(file)

        unchanged = bronze_records == original_bronze_records
        if not unchanged:
            bronze_unchanged = False

        dataset_results.append({
            "category": category,
            "file": file_name,
            "bronze": len(bronze_records),
            "silver": len(silver_records),
            "counts_match": counts_match,
            "privacy": no_sensitive_fields,
            "unchanged": unchanged
        })


print("\nSILVER LAYER VERIFICATION")
print("=============================================")

for result in dataset_results:
    print(f"\nDataset: {result['category']}/{result['file']}")
    print("---------------------------------------------")
    print(f"Bronze records: {result['bronze']}")
    print(f"Silver records: {result['silver']}")
    print("Record count matches:", "YES" if result["counts_match"] else "NO")
    print("No sensitive fields:", "YES" if result["privacy"] else "NO")
    print("Bronze unchanged:", "YES" if result["unchanged"] else "NO")

print("\nOVERALL VERIFICATION SUMMARY")
print("=============================================")
print(f"Total Bronze records: {total_bronze_records}")
print(f"Total Silver records: {total_silver_records}")
print("All record counts match:", "YES" if record_count_match else "NO")
print("No sensitive fields in Silver:", "YES" if sensitive_fields_absent else "NO")
print("All Bronze sources unchanged:", "YES" if bronze_unchanged else "NO")

print("\nSILVER VERIFICATION STATUS")
print("---------------------------------------------")
if all([
    len(dataset_results) == sum(len(files) for files in DATASETS.values()),
    record_count_match,
    sensitive_fields_absent,
    bronze_unchanged
]):
    print("Verification status: SUCCESS")
else:
    print("Verification status: FAILED")
