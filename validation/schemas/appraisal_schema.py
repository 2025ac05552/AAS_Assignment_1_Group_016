from pydantic import BaseModel, Field, ConfigDict


class AppraisalSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    appraisal_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    review_period: str = Field(min_length=1)

    technical_rating: float = Field(ge=0, le=5)
    delivery_rating: float = Field(ge=0, le=5)
    collaboration_rating: float = Field(ge=0, le=5)
    leadership_rating: float = Field(ge=0, le=5)

    strengths: list[str]
    improvement_areas: list[str]
    manager_summary: str = Field(min_length=1)