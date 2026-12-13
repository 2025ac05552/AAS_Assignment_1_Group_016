
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from validation.quarantine_handler import (
    quarantine_records,
    QUARANTINE_FILE
)


TEST_FILE = (
    PROJECT_ROOT
    / "data"
    / "source_data"
    / "quality_test"
    / "malformed_records.json"
)

with open(TEST_FILE, "r", encoding="utf-8-sig") as file:
    malformed_records = json.load(file)


rejection_reasons = {
    "BAD001": ["Missing mandatory field: experience_years"],
    "BAD002": ["Missing mandatory fields: version, effective_date"],
    "BAD003": ["Sensitive personal information detected"],
    "BAD004": ["Invalid competency levels"]
}


# Test 1: Quarantine processing
print("\nQUARANTINE PROCESSING")
print("---------------------------------------------")

total_quarantined = 0

for record in malformed_records:

    record_id = record.get("record_id", "UNKNOWN")

    added_count = quarantine_records(
        records=[record],
        source_file="malformed_records.json",
        category="quality_test",
        rejection_reasons=rejection_reasons.get(
            record_id,
            ["Validation failure"]
        )
    )

    total_quarantined += added_count

print(f"Input records: {len(malformed_records)}")
print(f"Newly quarantined records: {total_quarantined}")


# Test 2: Verify quarantine entries
print("\nQUARANTINE VERIFICATION")
print("---------------------------------------------")

with open(QUARANTINE_FILE, "r", encoding="utf-8-sig") as file:
    quarantined_records = json.load(file)

print(f"Total records in quarantine: {len(quarantined_records)}")

required_fields = {
    "record_id",
    "source_file",
    "category",
    "rejection_reasons",
    "quarantine_timestamp",
    "original_record"
}

valid_entries = all(
    required_fields.issubset(entry.keys())
    for entry in quarantined_records
)

print(
    "Required metadata present:",
    "YES" if valid_entries else "NO"
)


# Verify source record IDs
expected_ids = {
    record["record_id"]
    for record in malformed_records
}

actual_ids = {
    record["record_id"]
    for record in quarantined_records
    if record["source_file"] == "malformed_records.json"
}

all_records_present = expected_ids.issubset(actual_ids)

print(
    "All malformed records present:",
    "YES" if all_records_present else "NO"
)


# Test 3: Duplicate prevention
print("\nDUPLICATE PREVENTION TEST")
print("---------------------------------------------")

duplicate_attempt = quarantine_records(
    records=[malformed_records[0]],
    source_file="malformed_records.json",
    category="quality_test",
    rejection_reasons=rejection_reasons["BAD001"]
)

print(f"Duplicate records added: {duplicate_attempt}")


# Overall result
all_passed = (
    valid_entries
    and all_records_present
    and duplicate_attempt == 0
)

print(
    "\nQUARANTINE TEST STATUS:",
    "SUCCESS" if all_passed else "FAILED"
)
