from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator


class WorkloadEventSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    event_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    event_type: str = Field(min_length=1)
    event_description: str = Field(min_length=1)
    start_date: date
    end_date: date
    impact_level: str = Field(min_length=1)
    learning_capacity_change_hours: float

    @model_validator(mode="after")
    def validate_event_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("Workload event end date cannot precede start date")
        return self
