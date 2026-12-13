from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeTransferSchema(BaseModel):
    """Structured metadata and content for knowledge-transfer documents."""

    model_config = ConfigDict(extra="allow")

    document_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    document_date: date
    topic: str = Field(min_length=1)
    content: str = Field(min_length=1)
    skills_mentioned: list[str] = Field(min_length=1)
    source_owner: str = Field(min_length=1)
