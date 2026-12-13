from pydantic import BaseModel, Field, ConfigDict
from typing import Optional


class InterviewFeedbackSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    feedback_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    interviewer_id: Optional[str] = None
    interview_stage: Optional[str] = None
    strengths: list[str] = Field(default_factory=list)
    improvement_areas: list[str] = Field(default_factory=list)
    feedback_summary: Optional[str] = None