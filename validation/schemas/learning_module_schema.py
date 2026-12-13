from pydantic import BaseModel, Field, ConfigDict


class LearningModuleSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    module_id: str = Field(min_length=1)
    module_name: str = Field(min_length=1)
    category: str = Field(min_length=1)
    skills: list[str] = Field(min_length=1)
    difficulty: str = Field(min_length=1)
    duration_hours: float = Field(gt=0)
    prerequisites: list[str]
    delivery_mode: str = Field(min_length=1)
