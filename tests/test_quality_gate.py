import json
import sys
from pathlib import Path
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from validation.schemas_checks import (
    EmployeeSchema,
    JobDescriptionSchema,
    CompetencySchema
)
from validation.privacy_checks import detect_sensitive_fields
from validation.quarantine_handler import (
    quarantine_records,
    QUARANTINE_FILE
)


SOURCE_FILE = (
    PROJECT_ROOT
    / "data"
    / "source_data"
    / "quality_test"
    / "malformed_records.json"
)

with open(SOURCE_FILE, "r", encoding="utf-8-sig") as file:
    malformed_records = json.load(file)

SCHEMA_BY_TYPE = {
    "employee": EmployeeSchema,
    "job_description": JobDescriptionSchema,
    "competency_matrix": CompetencySchema
}

print("\nQUALITY-GATE DEMONSTRATION")
print("=============================================")

expected_ids = {record["record_id"] for record in malformed_records}
processed_ids = set()
rejected_count = 0
schema_rejections = 0
privacy_rejections = 0

for record in malformed_records:
    record_id = record["record_id"]
    record_type = record["record_type"]
    reasons = []

    schema = SCHEMA_BY_TYPE[record_type]

    try:
        schema.model_validate(record)
    except ValidationError:
        reasons.append("Schema validation failed")
        schema_rejections += 1

    sensitive_fields = detect_sensitive_fields(record)
    if sensitive_fields:
        reasons.append("Sensitive personal information detected; privacy review required")
        privacy_rejections += 1

    if reasons:
        quarantine_records(
            records=[record],
            source_file="malformed_records.json",
            category="quality_test",
            rejection_reasons=reasons
        )
        rejected_count += 1
        processed_ids.add(record_id)
        print(f"{record_id}: REJECTED - {', '.join(reasons)}")
    else:
        print(f"{record_id}: UNEXPECTED PASS")

with open(QUARANTINE_FILE, "r", encoding="utf-8-sig") as file:
    quarantine_data = json.load(file)

quality_test_entries = {
    item["record_id"]: item
    for item in quarantine_data
    if item.get("source_file") == "malformed_records.json"
    and item.get("category") == "quality_test"
}

all_quarantined = expected_ids.issubset(quality_test_entries.keys())

# Confirm the sensitive values in BAD003 are masked in quarantine.
bad003_entry = quality_test_entries.get("BAD003", {})
bad003_copy = bad003_entry.get("original_record", {})
personal_info = bad003_copy.get("personal_information", {})
bad003_masked = (
    personal_info.get("email") == "[REDACTED]"
    and personal_info.get("phone") == "[REDACTED]"
    and personal_info.get("national_id") == "[REDACTED]"
)

quarantine_text = json.dumps(quarantine_data, ensure_ascii=False)
raw_pii_absent = "confidential.test@example.invalid" not in quarantine_text

# Reprocessing a record must not create another quarantine entry.
duplicate_attempt = quarantine_records(
    records=[malformed_records[0]],
    source_file="malformed_records.json",
    category="quality_test",
    rejection_reasons=["Repeat test"]
)

print("\nQUALITY-GATE SUMMARY")
print("---------------------------------------------")
print(f"Malformed records tested: {len(malformed_records)}")
print(f"Schema rejections: {schema_rejections}")
print(f"Privacy rejections: {privacy_rejections}")
print(f"Records present in quarantine: {'YES' if all_quarantined else 'NO'}")
print(f"BAD003 masked in quarantine: {'YES' if bad003_masked else 'NO'}")
print(f"Raw BAD003 email absent from quarantine: {'YES' if raw_pii_absent else 'NO'}")
print(f"Duplicate records added: {duplicate_attempt}")

all_passed = (
    len(malformed_records) == 4
    and processed_ids == expected_ids
    and schema_rejections == 3
    and privacy_rejections == 1
    and all_quarantined
    and bad003_masked
    and raw_pii_absent
    and duplicate_attempt == 0
)

print("\nQUALITY-GATE TEST STATUS:", "SUCCESS" if all_passed else "FAILED")
