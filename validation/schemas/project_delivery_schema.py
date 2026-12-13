from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProjectDeliverySchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    delivery_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    project_name: str = Field(min_length=1)
    project_role: str = Field(min_length=1)
    project_start_date: date
    target_milestone_date: date
    delivery_status: str = Field(min_length=1)
    responsibilities: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_project_dates(self):
        if self.target_milestone_date < self.project_start_date:
            raise ValueError(
                "Target milestone date cannot precede project start date"
            )
        return self
