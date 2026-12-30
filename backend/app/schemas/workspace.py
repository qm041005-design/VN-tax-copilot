"""Schemas cho lưu tìm kiếm và ghi chú (RFP RES 08)."""
import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.source import TaxType


class SearchQuery(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    tax_type: TaxType | None = None
    tax_period: str | None = Field(default=None, max_length=32)
    research_as_of: date | None = None
    doc_type: str | None = Field(default=None, max_length=50)


class SavedSearchCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    query: SearchQuery


class SavedSearchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    matter_id: uuid.UUID
    created_by: str
    name: str
    query: dict
    created_at: datetime


class AnnotationCreate(BaseModel):
    text: str = Field(min_length=1, max_length=2000)

    @field_validator("text")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Ghi chú không được để trống")
        return v


class AnnotationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    history_id: uuid.UUID
    author: str
    text: str
    created_at: datetime


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    matter_id: uuid.UUID
    filename: str
    kind: str
    size: int
    sha256: str
    has_text: bool
    uploaded_by: str
    created_at: datetime


class DocumentHit(BaseModel):
    document_id: uuid.UUID
    filename: str
    text: str
