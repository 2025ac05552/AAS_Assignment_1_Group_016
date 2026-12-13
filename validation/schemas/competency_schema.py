from pydantic import BaseModel, Field, ConfigDict


class CompetencyLevelSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    current_level: int = Field(ge=0, le=4)
    required_level: int = Field(ge=0, le=4)


class CompetencySchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    matrix_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)

    competencies: dict[str, CompetencyLevelSchema] = Field(
        min_length=1
    )