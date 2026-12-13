import json
import sys
from pathlib import Path
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from validation.schemas_checks import (
    EmployeeSchema,
    JourneySchema,
    ResumeSchema,
    JobDescriptionSchema,
    InterviewFeedbackSchema,
    AppraisalSchema,
    Feedback360Schema,
    CompetencySchema,
    ExpectationsSchema,
    LearningModuleSchema,
    EvaluationRubricSchema,
    EmployeeScheduleSchema,
    LeaveRecordSchema,
    WorkloadEventSchema,
    ProjectDeliverySchema,
    WorkStackRequirementSchema,
    POCBriefSchema,
    MeetingNoteSchema,
    TranscriptSchema,
    KnowledgeTransferSchema
)
from validation.quality_checks import (
    check_duplicate_record_ids,
    check_outdated_versions,
    check_conflicting_feedback
)
from validation.privacy_checks import (
    detect_sensitive_fields,
    mask_sensitive_data
)
from validation.quarantine_handler import quarantine_records


# Current JD versions are maintained here as the reference for quality checks.
CURRENT_JD_VERSIONS = {
    "JD001": "1.0",
    "JD002": "1.0",
    "JD003": "1.0",
    "JD004": "2.0",
    "JD005": "2.0",
    "JD006": "2.0"
}

CURRENT_RUBRIC_VERSION = "1.0"


# Each entry identifies its Bronze/Silver category, schema and record ID.
DATASET_CONFIG = [
    {"category": "employee_role", "file_name": "employees.json",
     "schema": EmployeeSchema, "id_field": "employee_id"},
    {"category": "employee_role", "file_name": "journey_cases.json",
     "schema": JourneySchema, "id_field": "case_id"},
    {"category": "employee_role", "file_name": "resumes.json",
     "schema": ResumeSchema, "id_field": "resume_id"},
    {"category": "employee_role", "file_name": "job_descriptions.json",
     "schema": JobDescriptionSchema, "id_field": "jd_id",
     "current_versions": CURRENT_JD_VERSIONS},
    {"category": "employee_role", "file_name": "interview_feedback.json",
     "schema": InterviewFeedbackSchema, "id_field": "feedback_id"},
    {"category": "employee_role", "file_name": "appraisals.json",
     "schema": AppraisalSchema, "id_field": "appraisal_id"},
    {"category": "employee_role", "file_name": "feedback_360.json",
     "schema": Feedback360Schema, "id_field": "feedback_360_id",
     "feedback_conflict_check": {
         "employee_field": "employee_id",
         "period_field": "review_period",
         "rating_field": "rating",
         "threshold": 3
     }},
    {"category": "employee_role", "file_name": "competency_matrices.json",
     "schema": CompetencySchema, "id_field": "matrix_id"},
    {"category": "employee_role", "file_name": "unsaid_expectations.json",
     "schema": ExpectationsSchema, "id_field": "expectation_id"},
    {"category": "learning", "file_name": "learning_catalogue.json",
     "schema": LearningModuleSchema, "id_field": "module_id"},
    {"category": "learning", "file_name": "evaluation_rubrics.json",
     "schema": EvaluationRubricSchema, "id_field": "rubric_id",
     "current_versions": CURRENT_RUBRIC_VERSION},
    {"category": "workforce", "file_name": "employee_schedules.json",
     "schema": EmployeeScheduleSchema, "id_field": "schedule_id"},
    {"category": "workforce", "file_name": "leave_records.json",
     "schema": LeaveRecordSchema, "id_field": "leave_id"},
    {"category": "workforce", "file_name": "workload_events.json",
     "schema": WorkloadEventSchema, "id_field": "event_id"},
    {"category": "projects", "file_name": "project_delivery.json",
     "schema": ProjectDeliverySchema, "id_field": "delivery_id"},
    {"category": "projects", "file_name": "work_stack_requirements.json",
     "schema": WorkStackRequirementSchema, "id_field": "requirement_id"},
    {"category": "projects", "file_name": "poc_briefs.json",
     "schema": POCBriefSchema, "id_field": "poc_id"},
    {"category": "adhoc", "file_name": "meeting_notes.json",
     "schema": MeetingNoteSchema, "id_field": "document_id"},
    {"category": "adhoc", "file_name": "transcripts.json",
     "schema": TranscriptSchema, "id_field": "document_id"},
    {"category": "adhoc", "file_name": "knowledge_transfer.json",
     "schema": KnowledgeTransferSchema, "id_field": "document_id"}
]


def transform_dataset(config):
    category = config["category"]
    file_name = config["file_name"]
    schema = config["schema"]
    id_field = config["id_field"]

    bronze_file = PROJECT_ROOT / "data" / "bronze" / category / file_name
    silver_directory = PROJECT_ROOT / "data" / "silver" / category
    silver_file = silver_directory / file_name

    with open(bronze_file, "r", encoding="utf-8-sig") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError(f"{file_name} must contain a JSON list.")

    silver_directory.mkdir(parents=True, exist_ok=True)

    if not records:
        if category == "workforce" and file_name == "employee_schedules.json":
            print("WARNING: Employee schedule feed is empty; schedule-dependent processing must use a fallback or be held.")
        with open(silver_file, "w", encoding="utf-8-sig") as file:
            json.dump([], file, indent=4)

        return {"total": 0, "valid": 0, "invalid": 0, "empty": True}

    valid_records = []
    invalid_records = []

    dictionary_records = [record for record in records if isinstance(record, dict)]
    duplicate_ids = check_duplicate_record_ids(dictionary_records, id_field)

    feedback_conflict_indexes = set()
    if "feedback_conflict_check" in config:
        conflicts = check_conflicting_feedback(
            records,
            **config["feedback_conflict_check"]
        )
        for conflict in conflicts.values():
            feedback_conflict_indexes.update(
                conflict["record_indexes"]
            )

    outdated_versions = {}
    if "current_versions" in config:
        current_versions = config["current_versions"]
        outdated_versions = check_outdated_versions(
            records,
            current_versions,
            version_field="version",
            id_field=id_field
        )

    for index, record in enumerate(records):
        if not isinstance(record, dict):
            invalid_records.append(record)
            quarantine_records(
                records=[record],
                source_file=file_name,
                category=category,
                rejection_reasons=["Record must be a JSON object"]
            )
            continue

        reasons = []
        record_id = record.get(id_field)

        try:
            validated_record = schema.model_validate(record)
            cleaned_record = validated_record.model_dump(mode="json")
        except ValidationError:
            reasons.append("Schema validation failed")
            cleaned_record = None

        if isinstance(record_id, str) and record_id in duplicate_ids:
            reasons.append("Duplicate record ID")

        if index in outdated_versions:
            reasons.append(
                f"Outdated or unregistered version: {outdated_versions[index]}"
            )

        if index in feedback_conflict_indexes:
            reasons.append(
                "Sharp conflict in feedback ratings; manual review required"
            )

        if reasons:
            invalid_records.append(record)
            quarantine_records(
                records=[record],
                source_file=file_name,
                category=category,
                rejection_reasons=reasons
            )
            continue

        if detect_sensitive_fields(cleaned_record):
            cleaned_record = mask_sensitive_data(cleaned_record)

        valid_records.append(cleaned_record)

    with open(silver_file, "w", encoding="utf-8-sig") as file:
        json.dump(valid_records, file, indent=4, ensure_ascii=False)

    return {
        "total": len(records),
        "valid": len(valid_records),
        "invalid": len(invalid_records),
        "empty": False
    }


def main():
    print("\nBRONZE TO SILVER TRANSFORMATION")
    print("=============================================")

    totals = {"total": 0, "valid": 0, "invalid": 0}

    for config in DATASET_CONFIG:
        result = transform_dataset(config)

        print(f"\nDataset: {config['category']}/{config['file_name']}")
        print("---------------------------------------------")

        if result["empty"]:
            print("Status: EMPTY DATASET - validation skipped")
        else:
            print(f"Total records: {result['total']}")
            print(f"Valid records: {result['valid']}")
            print(f"Invalid records: {result['invalid']}")

        for key in totals:
            totals[key] += result[key]

    print("\nBRONZE TO SILVER TRANSFORMATION SUMMARY")
    print("=============================================")
    print(f"Total Bronze records: {totals['total']}")
    print(f"Valid records: {totals['valid']}")
    print(f"Invalid records: {totals['invalid']}")
    print(f"Records written to Silver: {totals['valid']}")

    print("\nTRANSFORMATION STATUS")
    print("---------------------------------------------")
    if totals["total"] == totals["valid"] + totals["invalid"]:
        print("Transformation status: SUCCESS")
    else:
        print("Transformation status: FAILED")


if __name__ == "__main__":
    main()
