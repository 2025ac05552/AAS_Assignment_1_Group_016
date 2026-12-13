from pydantic import BaseModel, Field, ConfigDict
from datetime import date
from typing import Optional


class EmployeeSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    employee_id: str = Field(min_length=1)
    employee_name: str = Field(min_length=1)
    department: str = Field(min_length=1)
    current_role: str = Field(min_length=1)
    experience_years: float = Field(ge=0)
    joining_date: date
    manager_id: Optional[str] = None