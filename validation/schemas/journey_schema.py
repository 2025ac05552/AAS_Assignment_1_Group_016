from pydantic import BaseModel, Field, ConfigDict, model_validator
from datetime import date


class JourneySchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    case_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    journey_type: str
    target_role: str = Field(min_length=1)
    current_jd_id: str = Field(min_length=1)
    target_jd_id: str = Field(min_length=1)
    start_date: date
    target_completion_date: date
    business_priority: str
    case_description: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_dates(self):
        if self.target_completion_date < self.start_date:
            raise ValueError(
                "Target completion date cannot precede start date"
            )
        return self