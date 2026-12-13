from pydantic import BaseModel, Field, ConfigDict


class Feedback360Schema(BaseModel):
    model_config = ConfigDict(extra="allow")

    feedback_360_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    reviewer_type: str = Field(min_length=1)
    review_period: str = Field(min_length=1)

    strengths: list[str]
    development_feedback: list[str]

    rating: float = Field(ge=0, le=5)