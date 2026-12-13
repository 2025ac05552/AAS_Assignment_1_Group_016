from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class WorkStackRequirementSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    requirement_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    project_id: str = Field(min_length=1)
    current_stack: list[str]
    target_stack: list[str] = Field(min_length=1)
    required_skills: list[str] = Field(min_length=1)
    priority: str = Field(min_length=1)
    required_by: date
    source: str = Field(min_length=1)
    approval_status: str = Field(min_length=1)
