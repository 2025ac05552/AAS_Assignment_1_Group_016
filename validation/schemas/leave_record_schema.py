from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator


class LeaveRecordSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    leave_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    leave_type: str = Field(min_length=1)
    start_date: date
    end_date: date
    approval_status: str = Field(min_length=1)

    @model_validator(mode="after")
    def validate_leave_dates(self):
        if self.end_date < self.start_date:
            raise ValueError("Leave end date cannot precede start date")
        return self
