"""Real database-backed dashboard statistics endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.document import Document, DocumentPage
from app.models.retrieval import DocumentChunk, QueryHistory

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


@router.get("/stats")
def dashboard_stats(db: Session = Depends(get_db)) -> dict:
    """Return real database counts and recent activity (never hardcoded)."""
    total_documents = db.query(func.count(Document.id)).scalar() or 0
    indexed_documents = (
        db.query(func.count(Document.id)).filter(Document.status == "indexed").scalar() or 0
    )
    failed_documents = (
        db.query(func.count(Document.id)).filter(Document.status == "failed").scalar() or 0
    )
    total_pages = db.query(func.count(DocumentPage.id)).scalar() or 0
    total_chunks = db.query(func.count(DocumentChunk.id)).scalar() or 0
    total_queries = db.query(func.count(QueryHistory.id)).scalar() or 0

    recent_docs = (
        db.query(Document).order_by(Document.created_at.desc()).limit(5).all()
    )
    recent_queries = (
        db.query(QueryHistory).order_by(QueryHistory.created_at.desc()).limit(5).all()
    )

    return {
        "total_documents": total_documents,
        "indexed_documents": indexed_documents,
        "failed_documents": failed_documents,
        "total_pages": total_pages,
        "total_chunks": total_chunks,
        "total_queries": total_queries,
        "recent_documents": [
            {
                "id": d.id,
                "name": d.original_filename,
                "status": d.status,
                "page_count": d.page_count,
                "created_at": d.created_at.isoformat(),
            }
            for d in recent_docs
        ],
        "recent_queries": [
            {
                "id": q.id,
                "question": q.question,
                "abstained": q.abstained,
                "confidence": q.confidence,
                "created_at": q.created_at.isoformat(),
            }
            for q in recent_queries
        ],
    }
