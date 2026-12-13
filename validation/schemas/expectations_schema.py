from pydantic import BaseModel, Field, ConfigDict
from datetime import date


class ExpectationsSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    expectation_id: str = Field(min_length=1)
    employee_id: str = Field(min_length=1)
    case_id: str = Field(min_length=1)
    document_date: date
    source_type: str = Field(min_length=1)
    formal_jd_reference: str = Field(min_length=1)
    expectations: list[str] = Field(min_length=1)
    review_status: str = Field(min_length=1)