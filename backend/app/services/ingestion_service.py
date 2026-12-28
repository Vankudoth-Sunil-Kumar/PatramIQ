"""Document ingestion, Patram 1.5 extraction orchestration, and lifecycle management."""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path
from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.document import Document, DocumentPage, ExtractionLog
from app.models.retrieval import DocumentChunk
from app.retrieval.chunker import chunk_extracted_page
from app.services.patram_client import PatramClient
from app.services.pdf_service import (
    PDFValidationError,
    compute_sha256,
    render_pdf_pages,
    sanitize_filename,
    validate_pdf_bytes,
)

logger = logging.getLogger("patramiq.ingestion")


class IngestionService:
    """Handles PDF upload, deduplication, rendering, Patram extraction, and deletion."""

    def __init__(self, settings: Settings, patram_client: PatramClient) -> None:
        self.settings = settings
        self.patram_client = patram_client

    def ingest_pdf(
        self,
        db: Session,
        filename: str,
        content: bytes,
        collection: str = "default",
        fixture_hints: dict[int, dict[str, Any]] | None = None,
    ) -> tuple[Document, bool]:
        """Validate, deduplicate, store, render, and extract a PDF document.

        Returns `(document, is_duplicate)`.
        """
        validate_pdf_bytes(content, max_size_mb=self.settings.max_upload_size_mb)
        sha256 = compute_sha256(content)

        existing = db.query(Document).filter(Document.sha256_hash == sha256).first()
        if existing is not None:
            return existing, True

        doc_id = str(uuid4())
        safe_name = sanitize_filename(filename)
        stored_name = f"{doc_id}_{safe_name}"
        self.settings.upload_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = self.settings.upload_dir / stored_name
        pdf_path.write_bytes(content)

        doc = Document(
            id=doc_id,
            filename=stored_name,
            original_filename=safe_name,
            file_path=str(pdf_path),
            sha256_hash=sha256,
            file_size_bytes=len(content),
            page_count=0,
            status="processing",
            collection=collection.strip() or "default",
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        self._process_document(db, doc, fixture_hints=fixture_hints)
        db.refresh(doc)
        return doc, False

    def reprocess_document(
        self,
        db: Session,
        document: Document,
        fixture_hints: dict[int, dict[str, Any]] | None = None,
    ) -> Document:
        """Re-render and re-run Patram extraction for an existing document."""
        db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).delete()
        db.query(DocumentPage).filter(DocumentPage.document_id == document.id).delete()
        document.status = "processing"
        document.error_message = None
        db.add(
            ExtractionLog(
                document_id=document.id,
                level="INFO",
                message="Reprocessing requested.",
            )
        )
        db.commit()
        self._process_document(db, document, fixture_hints=fixture_hints)
        db.refresh(document)
        return document

    def delete_document(self, db: Session, document: Document) -> None:
        """Delete document database records, uploaded PDF, and rendered page images."""
        pdf_path = Path(document.file_path)
        if pdf_path.exists():
            pdf_path.unlink(missing_ok=True)

        pages_dir = self.settings.rendered_pages_dir / document.id
        if pages_dir.exists():
            shutil.rmtree(pages_dir, ignore_errors=True)

        db.delete(document)
        db.commit()

    def _process_document(
        self,
        db: Session,
        doc: Document,
        fixture_hints: dict[int, dict[str, Any]] | None = None,
    ) -> None:
        pages_dir = self.settings.rendered_pages_dir / doc.id
        try:
            rendered_pages = render_pdf_pages(
                pdf_path=Path(doc.file_path),
                output_dir=pages_dir,
                dpi=self.settings.pdf_render_dpi,
            )
        except PDFValidationError as exc:
            doc.status = "failed"
            doc.error_message = str(exc)
            db.add(
                ExtractionLog(
                    document_id=doc.id,
                    level="ERROR",
                    message=f"PDF rendering failed: {exc}",
                )
            )
            db.commit()
            return

        doc.page_count = len(rendered_pages)
        db.add(
            ExtractionLog(
                document_id=doc.id,
                level="INFO",
                message=f"Rendered {doc.page_count} page(s) at {self.settings.pdf_render_dpi} DPI.",
            )
        )
        db.commit()

        failed_pages = 0
        for rendered in rendered_pages:
            hint = (fixture_hints or {}).get(rendered.page_number)
            try:
                extraction = self.patram_client.extract_page(
                    image_path=rendered.image_path,
                    document_id=doc.id,
                    page_number=rendered.page_number,
                    fixture_hint=hint,
                )
                page_row = DocumentPage(
                    document_id=doc.id,
                    page_number=rendered.page_number,
                    image_path=str(rendered.image_path),
                    provider_mode=extraction.provider_mode,
                    is_simulated=extraction.is_simulated,
                    model_id=extraction.model_id,
                    headings_json=json.dumps(extraction.headings, ensure_ascii=False),
                    extracted_text=extraction.extracted_text,
                    tables_json=json.dumps(
                        [t.model_dump() for t in extraction.tables], ensure_ascii=False
                    ),
                    structured_fields_json=json.dumps(
                        extraction.structured_fields, ensure_ascii=False
                    ),
                    raw_output=extraction.raw_output,
                    plain_text_baseline=rendered.plain_text_baseline,
                    extraction_status="completed",
                    latency_ms=extraction.latency_ms,
                )
                db.add(page_row)
                page_chunks = chunk_extracted_page(
                    document_id=doc.id,
                    document_name=doc.original_filename,
                    collection=doc.collection,
                    page_number=rendered.page_number,
                    headings=extraction.headings,
                    extracted_text=extraction.extracted_text,
                    tables=[t.model_dump() for t in extraction.tables],
                    structured_fields=extraction.structured_fields,
                    is_simulated=extraction.is_simulated,
                    max_chars=self.settings.chunk_max_chars,
                    overlap_chars=self.settings.chunk_overlap_chars,
                )
                for c in page_chunks:
                    db.add(
                        DocumentChunk(
                            id=c.chunk_id,
                            document_id=c.document_id,
                            document_name=c.document_name,
                            collection=c.collection,
                            page_number=c.page_number,
                            chunk_index=c.chunk_index,
                            chunk_type=c.chunk_type,
                            section_heading=c.section_heading,
                            content=c.content,
                            metadata_json=json.dumps(c.metadata, ensure_ascii=False),
                            is_simulated=c.is_simulated,
                        )
                    )
                for warning in extraction.warnings:
                    db.add(
                        ExtractionLog(
                            document_id=doc.id,
                            page_number=rendered.page_number,
                            level="WARNING",
                            message=warning,
                        )
                    )
            except Exception as exc:
                failed_pages += 1
                logger.exception(
                    "Patram extraction failed for doc=%s page=%s",
                    doc.id,
                    rendered.page_number,
                )
                db.add(
                    DocumentPage(
                        document_id=doc.id,
                        page_number=rendered.page_number,
                        image_path=str(rendered.image_path),
                        provider_mode=self.settings.patram_mode,
                        is_simulated=self.settings.patram_mode == "fixture",
                        model_id=self.settings.patram_model_id,
                        plain_text_baseline=rendered.plain_text_baseline,
                        extraction_status="failed",
                        error_message=str(exc),
                    )
                )
                db.add(
                    ExtractionLog(
                        document_id=doc.id,
                        page_number=rendered.page_number,
                        level="ERROR",
                        message=f"Patram extraction failed: {exc}",
                    )
                )

        if failed_pages == len(rendered_pages):
            doc.status = "failed"
            doc.error_message = "All pages failed Patram extraction."
        elif failed_pages > 0:
            doc.status = "indexed"
            doc.error_message = f"{failed_pages} of {len(rendered_pages)} page(s) failed extraction."
        else:
            doc.status = "indexed"
            doc.error_message = None

        db.add(
            ExtractionLog(
                document_id=doc.id,
                level="INFO",
                message=f"Ingestion finished with status={doc.status}.",
            )
        )
        db.commit()
