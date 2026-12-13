
import json
import sys
from copy import deepcopy
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from validation.privacy_checks import (
    detect_sensitive_fields,
    mask_sensitive_data,
    detect_email_addresses,
    detect_phone_numbers
)


# Load intentionally malformed test records
TEST_FILE = (
    PROJECT_ROOT
    / "data"
    / "source_data"
    / "quality_test"
    / "malformed_records.json"
)

with open(TEST_FILE, "r", encoding="utf-8-sig") as file:
    records = json.load(file)


# Locate BAD003
bad_record = next(
    (
        record for record in records
        if "BAD003" in str(record)
    ),
    None
)

if bad_record is None:
    raise ValueError("BAD003 record not found in malformed_records.json")


# Test 1: Detect sensitive fields
print("\nPRIVACY DETECTION TEST")
print("---------------------------------------------")

detected_fields = detect_sensitive_fields(bad_record)

print(f"Record tested: BAD003")
print(f"Sensitive fields detected: {len(detected_fields)}")

for field in detected_fields:
    print(f"Detected: {field}")


# Preserve the source record for an integrity comparison.
original_record_copy = deepcopy(bad_record)

# Test 2: Mask sensitive values
print("\nPRIVACY MASKING TEST")
print("---------------------------------------------")

masked_record = mask_sensitive_data(bad_record)

for field in detected_fields:
    print(f"Masked field: {field}")


# Test 3: Verify original record is unchanged
print("\nBRONZE DATA INTEGRITY TEST")
print("---------------------------------------------")

original_unchanged = bad_record == original_record_copy

# The masked copy should differ because sensitive values are redacted.
masking_applied = bad_record != masked_record

print(
    "Original source record unchanged:",
    "YES" if original_unchanged else "NO"
)
print("Sensitive values masked in copy:",
      "YES" if masking_applied else "NO")


# Test 4: Free-text detection
print("\nFREE-TEXT PII DETECTION TEST")
print("---------------------------------------------")

sample_text = (
    "Contact the employee at test@example.com "
    "or phone +91 9876543210."
)

emails = detect_email_addresses(sample_text)
phones = detect_phone_numbers(sample_text)
masked_text_record = mask_sensitive_data({"notes": sample_text})
free_text_masked = (
    "test@example.com" not in masked_text_record["notes"]
    and "9876543210" not in masked_text_record["notes"]
)

print(f"Email addresses detected: {len(emails)}")
print(f"Phone-like values detected: {len(phones)}")
print("Free-text PII masked:", "YES" if free_text_masked else "NO")

# An ISO date must not be mistaken for a phone number.
date_false_positive_absent = not detect_sensitive_fields({"joining_date": "2026-12-01"})

# Overall test status
all_passed = (
    len(detected_fields) == 3
    and masking_applied
    and original_unchanged
    and len(emails) > 0
    and len(phones) > 0
    and free_text_masked
    and date_false_positive_absent
)

print("\nPRIVACY TEST STATUS:",
      "SUCCESS" if all_passed else "FAILED")
