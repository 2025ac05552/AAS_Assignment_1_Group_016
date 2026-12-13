from pydantic import BaseModel, Field, ConfigDict
from datetime import date


class JobDescriptionSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    jd_id: str = Field(min_length=1)
    role_title: str = Field(min_length=1)
    department: str = Field(min_length=1)
    role_level: str = Field(min_length=1)
    version: str = Field(min_length=1)
    required_skills: list[str]
    responsibilities: list[str]
    experience_required_years: float = Field(ge=0)
    effective_date: date