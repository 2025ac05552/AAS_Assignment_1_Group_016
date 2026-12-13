from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EmployeeScheduleSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    schedule_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    effective_from: date
    working_days: list[str] = Field(min_length=1)
    working_hours_per_day: float = Field(gt=0, le=24)
    available_learning_hours_per_week: float = Field(ge=0, le=168)
    shift: str = Field(min_length=1)

    @field_validator("working_days")
    @classmethod
    def validate_working_days(cls, value):
        valid_days = {
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday"
        }
        if any(day not in valid_days for day in value):
            raise ValueError("working_days contains an invalid weekday")
        if len(value) != len(set(value)):
            raise ValueError("working_days cannot contain duplicates")
        return value
