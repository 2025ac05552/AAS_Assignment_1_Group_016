from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class TranscriptSchema(BaseModel):
    """Structured metadata and content for meeting/discussion transcripts."""

    model_config = ConfigDict(extra="allow")

    document_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    meeting_date: date
    document_type: str = Field(min_length=1)
    content: str = Field(min_length=1)
    participants: list[str] = Field(min_length=1)
    source_owner: str = Field(min_length=1)
