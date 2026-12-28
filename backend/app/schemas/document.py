"""Pydantic schemas for document ingestion, inspection, and deletion."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class DocumentPageResponse(BaseModel):
    """Page-level Patram extraction view."""

    id: str
    document_id: str
    page_number: int
    image_path: str
    provider_mode: str
    is_simulated: bool
    model_id: str
    headings: list[str] = Field(default_factory=list)
    extracted_text: str = ""
    tables: list[dict[str, Any]] = Field(default_factory=list)
    structured_fields: dict[str, Any] = Field(default_factory=dict)
    raw_output: str = ""
    extraction_status: str
    latency_ms: float
    error_message: str | None = None


class ExtractionLogResponse(BaseModel):
    """Audit log entry for document processing."""

    id: str
    page_number: int | None = None
    level: str
    message: str
    created_at: datetime


class DocumentSummaryResponse(BaseModel):
    """Document metadata and status summary."""

    id: str
    filename: str
    original_filename: str
    sha256_hash: str
    file_size_bytes: int
    page_count: int
    status: str
    collection: str
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime


class DocumentDetailResponse(DocumentSummaryResponse):
    """Full document detail including pages and extraction logs."""

    pages: list[DocumentPageResponse] = Field(default_factory=list)
    logs: list[ExtractionLogResponse] = Field(default_factory=list)


class DocumentUploadResponse(BaseModel):
    """Result of uploading a PDF document."""

    document: DocumentSummaryResponse
    is_duplicate: bool = False
    message: str
