"""Document upload, listing, inspection, reprocessing, and deletion endpoints."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.models.document import Document, DocumentPage
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentPageResponse,
    DocumentSummaryResponse,
    DocumentUploadResponse,
    ExtractionLogResponse,
)
from app.services.ingestion_service import IngestionService
from app.services.patram_client import PatramClient
from app.services.pdf_service import PDFValidationError

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


def _to_summary(doc: Document) -> DocumentSummaryResponse:
    return DocumentSummaryResponse(
        id=doc.id,
        filename=doc.filename,
        original_filename=doc.original_filename,
        sha256_hash=doc.sha256_hash,
        file_size_bytes=doc.file_size_bytes,
        page_count=doc.page_count,
        status=doc.status,
        collection=doc.collection,
        error_message=doc.error_message,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


def _to_page_response(page: DocumentPage) -> DocumentPageResponse:
    return DocumentPageResponse(
        id=page.id,
        document_id=page.document_id,
        page_number=page.page_number,
        image_path=page.image_path,
        provider_mode=page.provider_mode,
        is_simulated=page.is_simulated,
        model_id=page.model_id,
        headings=json.loads(page.headings_json or "[]"),
        extracted_text=page.extracted_text,
        tables=json.loads(page.tables_json or "[]"),
        structured_fields=json.loads(page.structured_fields_json or "{}"),
        raw_output=page.raw_output,
        extraction_status=page.extraction_status,
        latency_ms=page.latency_ms,
        error_message=page.error_message,
    )


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    collection: str = Form("default"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DocumentUploadResponse:
    """Upload a PDF, detect duplicates, render pages, and run Patram extraction."""
    content = await file.read()
    service = IngestionService(settings, PatramClient(settings))
    try:
        doc, is_duplicate = service.ingest_pdf(
            db=db,
            filename=file.filename or "document.pdf",
            content=content,
            collection=collection,
        )
    except PDFValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return DocumentUploadResponse(
        document=_to_summary(doc),
        is_duplicate=is_duplicate,
        message=(
            "Duplicate document detected; returning existing record."
            if is_duplicate
            else "Document uploaded and processed."
        ),
    )


@router.get("", response_model=list[DocumentSummaryResponse])
def list_documents(
    status_filter: str | None = None,
    collection: str | None = None,
    db: Session = Depends(get_db),
) -> list[DocumentSummaryResponse]:
    """List uploaded documents with optional status or collection filtering."""
    query = db.query(Document)
    if status_filter:
        query = query.filter(Document.status == status_filter)
    if collection:
        query = query.filter(Document.collection == collection)
    docs = query.order_by(Document.created_at.desc()).all()
    return [_to_summary(d) for d in docs]


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(
    document_id: str,
    db: Session = Depends(get_db),
) -> DocumentDetailResponse:
    """Return document metadata, page-level extractions, and extraction logs."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    summary = _to_summary(doc)
    return DocumentDetailResponse(
        **summary.model_dump(),
        pages=[_to_page_response(p) for p in doc.pages],
        logs=[
            ExtractionLogResponse(
                id=log.id,
                page_number=log.page_number,
                level=log.level,
                message=log.message,
                created_at=log.created_at,
            )
            for log in doc.logs
        ],
    )


@router.get("/{document_id}/pages/{page_number}/image")
def get_page_image(
    document_id: str,
    page_number: int,
    db: Session = Depends(get_db),
) -> FileResponse:
    """Serve the rendered PNG image for a specific document page."""
    page = (
        db.query(DocumentPage)
        .filter(
            DocumentPage.document_id == document_id,
            DocumentPage.page_number == page_number,
        )
        .first()
    )
    if page is None or not Path(page.image_path).exists():
        raise HTTPException(status_code=404, detail="Rendered page image not found.")
    return FileResponse(page.image_path, media_type="image/png")


@router.post("/{document_id}/reprocess", response_model=DocumentSummaryResponse)
def reprocess_document(
    document_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> DocumentSummaryResponse:
    """Re-render and re-run Patram extraction for an existing document."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    service = IngestionService(settings, PatramClient(settings))
    updated = service.reprocess_document(db, doc)
    return _to_summary(updated)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: str,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> None:
    """Delete a document and its rendered pages."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    service = IngestionService(settings, PatramClient(settings))
    service.delete_document(db, doc)
