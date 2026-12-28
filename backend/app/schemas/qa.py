"""Pydantic schemas for grounded Q&A, citations, and cross-document comparison."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class Citation(BaseModel):
    """Verified source citation pointing to an exact document and page."""

    document_id: str
    document_name: str
    page_number: int
    chunk_id: str
    section_heading: str = ""
    excerpt: str
    hybrid_score: float
    dense_score: float = 0.0
    bm25_score: float = 0.0
    is_simulated: bool = False


class AskRequest(BaseModel):
    """Natural-language question request."""

    question: str = Field(..., min_length=2, max_length=2000)
    document_ids: list[str] | None = None
    collection: str | None = None
    top_k: int | None = Field(default=None, ge=1, le=20)


class AskResponse(BaseModel):
    """Evidence-grounded answer response with explicit abstention support."""

    question: str
    answer: str
    abstained: bool
    abstention_reason: str | None = None
    confidence: float
    evidence_sufficiency: Literal["sufficient", "partial", "insufficient"]
    has_conflicts: bool = False
    citations: list[Citation] = Field(default_factory=list)
    retrieval_latency_ms: float
    total_latency_ms: float


class QueryHistoryItem(BaseModel):
    """Persisted Q&A history item."""

    id: str
    question: str
    answer: str
    abstained: bool
    confidence: float
    citations: list[Citation] = Field(default_factory=list)
    latency_ms: float
    created_at: datetime


class CompareRequest(BaseModel):
    """Cross-document comparison request."""

    topic: str = Field(..., min_length=2, max_length=500)
    document_ids: list[str] = Field(..., min_length=2, max_length=10)


class ComparisonRow(BaseModel):
    """Single compared document's evidence for a topic."""

    document_id: str
    document_name: str
    page_number: int
    section_heading: str
    extracted_evidence: str
    key_numbers: list[str] = Field(default_factory=list)
    relevance_score: float


class CompareResponse(BaseModel):
    """Cross-document comparison output with conflict & agreement detection."""

    topic: str
    rows: list[ComparisonRow] = Field(default_factory=list)
    conflict_detected: bool = False
    conflict_summary: str = ""
    repeated_terms: list[str] = Field(default_factory=list)
