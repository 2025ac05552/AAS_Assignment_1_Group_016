import json
import sys
from pathlib import Path
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from validation.schemas_checks import (
    LearningModuleSchema,
    EvaluationRubricSchema
)
from validation.quality_checks import check_outdated_versions


BRONZE_DIRECTORY = PROJECT_ROOT / "data" / "bronze" / "learning"
CURRENT_RUBRIC_VERSION = "1.0"


# --------------------------------------------------
# LEARNING CATALOGUE SCHEMA VALIDATION
# --------------------------------------------------

with open(
    BRONZE_DIRECTORY / "learning_catalogue.json",
    "r",
    encoding="utf-8-sig"
) as file:
    learning_modules = json.load(file)

module_valid = 0
module_invalid = 0

for record in learning_modules:
    try:
        LearningModuleSchema.model_validate(record)
        module_valid += 1
    except ValidationError:
        module_invalid += 1


# --------------------------------------------------
# EVALUATION RUBRIC SCHEMA VALIDATION
# --------------------------------------------------

with open(
    BRONZE_DIRECTORY / "evaluation_rubrics.json",
    "r",
    encoding="utf-8-sig"
) as file:
    rubrics = json.load(file)

rubric_valid = 0
rubric_invalid = 0

for record in rubrics:
    try:
        EvaluationRubricSchema.model_validate(record)
        rubric_valid += 1
    except ValidationError:
        rubric_invalid += 1


# --------------------------------------------------
# RUBRIC VERSION VALIDATION
# --------------------------------------------------

outdated_versions = check_outdated_versions(
    rubrics,
    CURRENT_RUBRIC_VERSION
)

# Create a test-only outdated rubric without changing the source dataset.
test_rubrics = [dict(record) for record in rubrics]
test_rubrics[0]["version"] = "0.9"
test_outdated_versions = check_outdated_versions(
    test_rubrics,
    CURRENT_RUBRIC_VERSION
)


# --------------------------------------------------
# NEGATIVE TEST: INVALID PASS THRESHOLD
# --------------------------------------------------

invalid_rubric = dict(rubrics[0])
invalid_rubric["pass_threshold"] = 120

try:
    EvaluationRubricSchema.model_validate(invalid_rubric)
    invalid_threshold_rejected = False
except ValidationError:
    invalid_threshold_rejected = True


# --------------------------------------------------
# PRINT RESULTS
# --------------------------------------------------

print("\nLEARNING CATALOGUE SCHEMA VALIDATION")
print("---------------------------------------------")
print(f"Total records: {len(learning_modules)}")
print(f"Valid records: {module_valid}")
print(f"Invalid records: {module_invalid}")

print("\nEVALUATION RUBRIC SCHEMA VALIDATION")
print("---------------------------------------------")
print(f"Total records: {len(rubrics)}")
print(f"Valid records: {rubric_valid}")
print(f"Invalid records: {rubric_invalid}")

print("\nRUBRIC VERSION CHECK")
print("---------------------------------------------")
print(f"Configured current version: {CURRENT_RUBRIC_VERSION}")
print(f"Outdated source rubrics: {outdated_versions}")
print(f"Test outdated rubric detection: {test_outdated_versions}")
print(
    "Invalid pass threshold rejected:",
    "YES" if invalid_threshold_rejected else "NO"
)

success = (
    module_valid == len(learning_modules)
    and module_invalid == 0
    and rubric_valid == len(rubrics)
    and rubric_invalid == 0
    and not outdated_versions
    and test_outdated_versions == {0: "0.9"}
    and invalid_threshold_rejected
)

print("\nLEARNING SCHEMA TEST STATUS")
print("---------------------------------------------")
print("SUCCESS" if success else "FAILED")
