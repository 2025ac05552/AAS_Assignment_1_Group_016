from pydantic import BaseModel, Field, ConfigDict


class ResumeSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    resume_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    education: str = Field(min_length=1)
    skills: list[str]
    projects: list[str]
    certifications: list[str]
    experience_summary: str = Field(min_length=1)
    source_document: str = Field(min_length=1)