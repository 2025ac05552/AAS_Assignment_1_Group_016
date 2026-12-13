import json
import sys
from pathlib import Path
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from validation.quality_checks import check_outdated_versions
from validation.schemas_checks import (
    EmployeeSchema,
    JourneySchema,
    ResumeSchema,
    JobDescriptionSchema,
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


DATASET_CONFIG = {
    "employee_role": {
        "employees.json": EmployeeSchema,
        "journey_cases.json": JourneySchema,
        "resumes.json": ResumeSchema,
        "job_descriptions.json": JobDescriptionSchema,
        "appraisals.json": AppraisalSchema,
        "feedback_360.json": Feedback360Schema,
        "competency_matrices.json": CompetencySchema,
        "unsaid_expectations.json": ExpectationsSchema
    },
    "learning": {
        "learning_catalogue.json": LearningModuleSchema,
        "evaluation_rubrics.json": EvaluationRubricSchema
    },
    "workforce": {
        "employee_schedules.json": EmployeeScheduleSchema,
        "leave_records.json": LeaveRecordSchema,
        "workload_events.json": WorkloadEventSchema
    },
    "projects": {
        "project_delivery.json": ProjectDeliverySchema,
        "work_stack_requirements.json": WorkStackRequirementSchema,
        "poc_briefs.json": POCBriefSchema
    },
    "adhoc": {
        "meeting_notes.json": MeetingNoteSchema,
        "transcripts.json": TranscriptSchema,
        "knowledge_transfer.json": KnowledgeTransferSchema
    }
}

results = []

print("\nDATASET SCHEMA VALIDATION")
print("=" * 65)

for category, datasets in DATASET_CONFIG.items():
    category_directory = PROJECT_ROOT / "data" / "bronze" / category

    print(f"\nCategory: {category}")
    print("-" * 65)

    for file_name, schema in datasets.items():
        file_path = category_directory / file_name

        with open(file_path, "r", encoding="utf-8-sig") as file:
            records = json.load(file)

        valid_count = 0
        invalid_count = 0

        for record in records:
            try:
                schema.model_validate(record)
                valid_count += 1
            except ValidationError:
                invalid_count += 1

        results.append({
            "category": category,
            "file": file_name,
            "total": len(records),
            "valid": valid_count,
            "invalid": invalid_count
        })

        print(
            f"{file_name:<30} Total: {len(records):>3}  "
            f"Valid: {valid_count:>3}  Invalid: {invalid_count:>3}"
        )


# Interview feedback is intentionally empty in the supplied synthetic data.
interview_file = (
    PROJECT_ROOT / "data" / "bronze" / "employee_role"
    / "interview_feedback.json"
)
with open(interview_file, "r", encoding="utf-8-sig") as file:
    interview_records = json.load(file)

if not interview_records:
    print("\nWARNING: interview_feedback.json is empty.")
    print("Schema validation skipped for this dataset.")


# Validate that job descriptions match the configured current versions.
CURRENT_JD_VERSIONS = {
    "JD001": "1.0",
    "JD002": "1.0",
    "JD003": "1.0",
    "JD004": "2.0",
    "JD005": "2.0",
    "JD006": "2.0"
}

with open(
    PROJECT_ROOT / "data" / "bronze" / "employee_role" / "job_descriptions.json",
    "r",
    encoding="utf-8-sig"
) as file:
    job_descriptions = json.load(file)

outdated_jds = check_outdated_versions(
    job_descriptions,
    CURRENT_JD_VERSIONS,
    version_field="version",
    id_field="jd_id"
)

# Test-only outdated version; the Bronze source remains unchanged.
test_job_descriptions = [dict(record) for record in job_descriptions]
test_job_descriptions[0]["version"] = "0.9"
test_outdated_jds = check_outdated_versions(
    test_job_descriptions,
    CURRENT_JD_VERSIONS,
    version_field="version",
    id_field="jd_id"
)

# Test malformed competency record BAD004.
source_test_file = (
    PROJECT_ROOT / "data" / "source_data" / "quality_test"
    / "malformed_records.json"
)
with open(source_test_file, "r", encoding="utf-8-sig") as file:
    malformed_records = json.load(file)

bad004 = next(
    record for record in malformed_records
    if record.get("record_id") == "BAD004"
)

try:
    CompetencySchema.model_validate(bad004)
    bad004_rejected = False
except ValidationError:
    bad004_rejected = True


# Project date validation: a milestone cannot precede project start.
project_directory = PROJECT_ROOT / "data" / "bronze" / "projects"
with open(project_directory / "project_delivery.json", "r", encoding="utf-8-sig") as file:
    project_records = json.load(file)
invalid_project = dict(project_records[0])
invalid_project["target_milestone_date"] = "2026-12-01"
try:
    ProjectDeliverySchema.model_validate(invalid_project)
    invalid_project_date_rejected = False
except ValidationError:
    invalid_project_date_rejected = True

# Required work-stack and PoC fields must be present.
with open(project_directory / "work_stack_requirements.json", "r", encoding="utf-8-sig") as file:
    work_stack_records = json.load(file)
invalid_work_stack = dict(work_stack_records[0])
invalid_work_stack["required_skills"] = []
try:
    WorkStackRequirementSchema.model_validate(invalid_work_stack)
    empty_required_skills_rejected = False
except ValidationError:
    empty_required_skills_rejected = True

with open(project_directory / "poc_briefs.json", "r", encoding="utf-8-sig") as file:
    poc_records = json.load(file)
invalid_poc = dict(poc_records[0])
invalid_poc["deadline"] = "not-a-date"
try:
    POCBriefSchema.model_validate(invalid_poc)
    invalid_poc_deadline_rejected = False
except ValidationError:
    invalid_poc_deadline_rejected = True

print("\nPROJECT VALIDATION NEGATIVE TESTS")
print("-" * 65)
print("Invalid project date range rejected:", "YES" if invalid_project_date_rejected else "NO")
print("Empty required skills rejected:", "YES" if empty_required_skills_rejected else "NO")
print("Invalid PoC deadline rejected:", "YES" if invalid_poc_deadline_rejected else "NO")

# Adhoc document validation negative tests.
adhoc_directory = PROJECT_ROOT / "data" / "bronze" / "adhoc"
with open(adhoc_directory / "meeting_notes.json", "r", encoding="utf-8-sig") as file:
    meeting_note_records = json.load(file)
invalid_meeting_note = dict(meeting_note_records[0])
invalid_meeting_note["content"] = ""
try:
    MeetingNoteSchema.model_validate(invalid_meeting_note)
    empty_meeting_note_content_rejected = False
except ValidationError:
    empty_meeting_note_content_rejected = True

with open(adhoc_directory / "transcripts.json", "r", encoding="utf-8-sig") as file:
    transcript_records = json.load(file)
invalid_transcript = dict(transcript_records[0])
invalid_transcript["participants"] = []
try:
    TranscriptSchema.model_validate(invalid_transcript)
    empty_transcript_participants_rejected = False
except ValidationError:
    empty_transcript_participants_rejected = True

with open(adhoc_directory / "knowledge_transfer.json", "r", encoding="utf-8-sig") as file:
    knowledge_transfer_records = json.load(file)
invalid_knowledge_transfer = dict(knowledge_transfer_records[0])
invalid_knowledge_transfer["document_date"] = "not-a-date"
try:
    KnowledgeTransferSchema.model_validate(invalid_knowledge_transfer)
    invalid_knowledge_transfer_date_rejected = False
except ValidationError:
    invalid_knowledge_transfer_date_rejected = True

print("\nADHOC DOCUMENT VALIDATION NEGATIVE TESTS")
print("-" * 65)
print("Empty meeting-note content rejected:", "YES" if empty_meeting_note_content_rejected else "NO")
print("Empty transcript participants rejected:", "YES" if empty_transcript_participants_rejected else "NO")
print("Invalid knowledge-transfer date rejected:", "YES" if invalid_knowledge_transfer_date_rejected else "NO")

total_records = sum(item["total"] for item in results)
total_valid = sum(item["valid"] for item in results)
total_invalid = sum(item["invalid"] for item in results)

print("\nOVERALL SCHEMA VALIDATION SUMMARY")
print("=" * 65)
print(f"Total records: {total_records}")
print(f"Valid records: {total_valid}")
print(f"Invalid records: {total_invalid}")
print(
    "BAD004 invalid competency levels rejected:",
    "YES" if bad004_rejected else "NO"
)
print("Outdated job descriptions in source data:", outdated_jds)
print("Test outdated JD detection:", test_outdated_jds)

print("\nSCHEMA VALIDATION STATUS")
print("-" * 65)
if (
    total_invalid == 0
    and bad004_rejected
    and not outdated_jds
    and test_outdated_jds == {0: "0.9"}
    and invalid_project_date_rejected
    and empty_required_skills_rejected
    and invalid_poc_deadline_rejected
    and empty_meeting_note_content_rejected
    and empty_transcript_participants_rejected
    and invalid_knowledge_transfer_date_rejected
):
    print("SUCCESS")
else:
    print("REVIEW REQUIRED")
