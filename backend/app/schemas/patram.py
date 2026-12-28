"""Schemas for Patram 1.5 document understanding requests and responses."""

from typing import Any, Literal
from pydantic import BaseModel, Field


class PatramTable(BaseModel):
    """Structured table extracted from a document page."""

    title: str | None = None
    headers: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    markdown: str = ""


class PatramPageExtraction(BaseModel):
    """Normalized page-level extraction output from Patram 1.5 (or labelled fixture)."""

    document_id: str
    page_number: int
    model_id: str
    provider_mode: Literal["vllm_openai", "huggingface_local", "fixture"]
    is_simulated: bool = Field(
        default=False,
        description="True only when running in offline fixture mode, never for live Patram 1.5 inference.",
    )
    headings: list[str] = Field(default_factory=list)
    extracted_text: str = ""
    tables: list[PatramTable] = Field(default_factory=list)
    structured_fields: dict[str, Any] = Field(default_factory=dict)
    raw_output: str = ""
    latency_ms: float = 0.0
    warnings: list[str] = Field(default_factory=list)


class PatramConnectivityStatus(BaseModel):
    """Honest connectivity and readiness status for Patram 1.5."""

    provider_mode: Literal["vllm_openai", "huggingface_local", "fixture"]
    model_id: str
    ready: bool
    is_live_patram: bool
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
