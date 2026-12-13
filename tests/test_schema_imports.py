import sys
from pathlib import Path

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
    CompetencyLevelSchema,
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


SCHEMAS = {
    "Employee schema": EmployeeSchema,
    "Journey schema": JourneySchema,
    "Resume schema": ResumeSchema,
    "Job description schema": JobDescriptionSchema,
    "Interview feedback schema": InterviewFeedbackSchema,
    "Appraisal schema": AppraisalSchema,
    "360 feedback schema": Feedback360Schema,
    "Competency schema": CompetencySchema,
    "Competency level schema": CompetencyLevelSchema,
    "Expectations schema": ExpectationsSchema,
    "Learning module schema": LearningModuleSchema,
    "Evaluation rubric schema": EvaluationRubricSchema,
    "Employee schedule schema": EmployeeScheduleSchema,
    "Leave record schema": LeaveRecordSchema,
    "Workload event schema": WorkloadEventSchema,
    "Project delivery schema": ProjectDeliverySchema,
    "Work-stack requirement schema": WorkStackRequirementSchema,
    "PoC brief schema": POCBriefSchema,
    "Meeting note schema": MeetingNoteSchema,
    "Transcript schema": TranscriptSchema,
    "Knowledge transfer schema": KnowledgeTransferSchema
}

print("\nSCHEMA IMPORT VERIFICATION")
print("---------------------------------------------")

for schema_name, schema_class in SCHEMAS.items():
    print(f"{schema_name}: PASS")

print("\nSCHEMA IMPORT STATUS: SUCCESS")
