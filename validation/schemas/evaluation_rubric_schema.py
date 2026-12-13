from pydantic import BaseModel, Field, ConfigDict


class EvaluationRubricSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    rubric_id: str = Field(min_length=1)
    module_id: str = Field(min_length=1)
    assessment_type: str = Field(min_length=1)
    criteria: list[str] = Field(min_length=1)
    pass_threshold: float = Field(ge=0, le=100)
    reviewer_role: str = Field(min_length=1)
    version: str = Field(min_length=1)
