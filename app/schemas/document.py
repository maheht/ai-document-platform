
from datetime import date

from pydantic import BaseModel, Field, ConfigDict


class DocumentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    document_type: str
    description: str | None = None
    document_date: date


class DocumentResponse(DocumentCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str = "uploaded"
    file_path: str | None = None
    original_filename: str | None = None

    # Background processing information
    processing_status: str = "pending"
    extracted_text: str | None = None
    processing_error: str | None = None

    # AI-generated summary
    ai_summary: str | None = None
