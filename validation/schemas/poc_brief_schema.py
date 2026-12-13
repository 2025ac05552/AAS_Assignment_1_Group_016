from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class POCBriefSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    poc_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    business_objective: str = Field(min_length=1)
    target_technology: list[str] = Field(min_length=1)
    expected_deliverables: list[str] = Field(min_length=1)
    deadline: date
    success_criteria: list[str] = Field(min_length=1)
    technical_owner: str = Field(min_length=1)
