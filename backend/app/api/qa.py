"""Question-answering and cross-document comparison API routes."""

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.models.retrieval import QueryHistory
from app.schemas.qa import (
    AskRequest,
    AskResponse,
    Citation,
    CompareRequest,
    CompareResponse,
    QueryHistoryItem,
)
from app.services.qa_service import QAService

router = APIRouter(prefix="/api/v1", tags=["qa"])


@router.post("/ask", response_model=AskResponse)
def ask_question(
    request: AskRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AskResponse:
    """Ask a natural-language question grounded in indexed Patram extractions."""
    service = QAService(settings)
    return service.ask(db, request, persist=True)


@router.get("/ask/history", response_model=list[QueryHistoryItem])
def get_query_history(
    limit: int = 20,
    db: Session = Depends(get_db),
) -> list[QueryHistoryItem]:
    """Return recent persisted questions and grounded answers."""
    rows = (
        db.query(QueryHistory)
        .order_by(QueryHistory.created_at.desc())
        .limit(min(max(limit, 1), 100))
        .all()
    )
    return [
        QueryHistoryItem(
            id=r.id,
            question=r.question,
            answer=r.answer,
            abstained=r.abstained,
            confidence=r.confidence,
            citations=[Citation(**c) for c in json.loads(r.citations_json or "[]")],
            latency_ms=r.latency_ms,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/compare", response_model=CompareResponse)
def compare_documents(
    request: CompareRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CompareResponse:
    """Compare information and detect conflicts across selected documents."""
    if len(request.document_ids) < 2:
        raise HTTPException(
            status_code=400, detail="Select at least 2 documents to compare."
        )
    service = QAService(settings)
    return service.compare_documents(db, request)
