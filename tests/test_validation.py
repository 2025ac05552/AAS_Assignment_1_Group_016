
import sys
from pathlib import Path
import json

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from validation.quality_checks import (
    check_duplicate_employee_ids,
    check_missing_employee_ids,
    check_negative_experience,
    check_duplicate_record_ids,
    check_missing_fields,
    check_invalid_ratings,
    check_conflicting_feedback
)


# --------------------------------------------------
# TEST 1: EXISTING EMPLOYEE QUALITY CHECKS
# --------------------------------------------------

employee_records = [
    {"employee_id": "EMP100", "experience_years": 2},
    {"employee_id": "EMP101", "experience_years": 3},
    {"employee_id": "EMP100", "experience_years": 4},
    {"employee_id": "", "experience_years": -1},
]

print("\nEMPLOYEE QUALITY CHECKS")
print("---------------------------------------------")

duplicates = check_duplicate_employee_ids(employee_records)
missing_ids = check_missing_employee_ids(employee_records)
invalid_experience = check_negative_experience(employee_records)

print("Duplicate employee IDs:", duplicates)
print("Missing employee ID indexes:", missing_ids)
print("Invalid experience indexes:", invalid_experience)


# --------------------------------------------------
# TEST 2: GENERIC DUPLICATE RECORD ID CHECK
# --------------------------------------------------

appraisal_records = [
    {"appraisal_id": "APR001"},
    {"appraisal_id": "APR002"},
    {"appraisal_id": "APR001"},
]

duplicate_appraisals = check_duplicate_record_ids(
    appraisal_records,
    "appraisal_id"
)

print("\nGENERIC DUPLICATE ID CHECK")
print("---------------------------------------------")
print("Duplicate appraisal IDs:", duplicate_appraisals)


# --------------------------------------------------
# TEST 3: MANDATORY FIELD CHECK
# --------------------------------------------------

jd_records = [
    {
        "jd_id": "JD001",
        "version": "1.0",
        "effective_date": "2026-10-01"
    },
    {
        "jd_id": "JD002",
        "version": "",
        "effective_date": None
    }
]

missing_fields = check_missing_fields(
    jd_records,
    ["jd_id", "version", "effective_date"]
)

print("\nMANDATORY FIELD CHECK")
print("---------------------------------------------")
print("Records with missing fields:", missing_fields)


# --------------------------------------------------
# TEST 4: INVALID RATING CHECK
# --------------------------------------------------

feedback_records = [
    {"rating": 4.5},
    {"rating": 6},
    {"rating": -1},
    {"rating": "invalid"}
]

invalid_ratings = check_invalid_ratings(
    feedback_records,
    ["rating"]
)

print("\nRATING VALIDATION CHECK")
print("---------------------------------------------")
print("Records with invalid ratings:", invalid_ratings)


# --------------------------------------------------
# TEST 5: SHARP FEEDBACK CONFLICT CHECK
# --------------------------------------------------

conflicting_feedback = [
    {
        "employee_id": "EMP200",
        "review_period": "2026-H1",
        "rating": 1
    },
    {
        "employee_id": "EMP200",
        "review_period": "2026-H1",
        "rating": 5
    },
    {
        "employee_id": "EMP201",
        "review_period": "2026-H1",
        "rating": 4
    }
]

feedback_conflicts = check_conflicting_feedback(
    conflicting_feedback,
    threshold=3
)

print("\nSHARP FEEDBACK CONFLICT CHECK")
print("---------------------------------------------")
print("Detected conflicts:", feedback_conflicts)


# --------------------------------------------------
# FINAL TEST STATUS
# --------------------------------------------------

tests_passed = (
    duplicates == {"EMP100"}
    and missing_ids == [3]
    and invalid_experience == [3]
    and duplicate_appraisals == {"APR001"}
    and missing_fields == {
        1: ["version", "effective_date"]
    }
    and invalid_ratings == {
        1: ["rating"],
        2: ["rating"],
        3: ["rating"]
    }
    and feedback_conflicts == {
        ("EMP200", "2026-H1"): {
            "minimum_rating": 1,
            "maximum_rating": 5,
            "record_indexes": [0, 1]
        }
    }
)

print("\nQUALITY CHECK TEST STATUS:",
      "SUCCESS" if tests_passed else "FAILED")
