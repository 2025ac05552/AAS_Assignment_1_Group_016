from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class MeetingNoteSchema(BaseModel):
    """Structured metadata and content for manager/project meeting notes."""

    model_config = ConfigDict(extra="allow")

    document_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    meeting_date: date
    document_type: str = Field(min_length=1)
    content: str = Field(min_length=1)
    source_owner: str = Field(min_length=1)
    approval_status: str = Field(min_length=1)
