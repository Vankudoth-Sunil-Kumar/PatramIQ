"""Unit and integration tests for Milestone 2: PDF rendering, DB persistence, and API."""

from pathlib import Path
import sys

import pymupdf as fitz
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import Settings, get_settings
from app.database.session import Base, create_db_engine, get_db
from app.main import app
from app.services.ingestion_service import IngestionService
from app.services.patram_client import PatramClient
from app.services.pdf_service import PDFValidationError, sanitize_filename, validate_pdf_bytes


def _make_sample_pdf_bytes(pages: list[str]) -> bytes:
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _setup_test_env(tmp_path: Path):
    db_path = tmp_path / "test.db"
    settings = Settings(
        patram_mode="fixture",
        database_url=f"sqlite:///{db_path}",
        upload_dir=tmp_path / "uploads",
        rendered_pages_dir=tmp_path / "pages",
        index_dir=tmp_path / "index",
    )
    settings.ensure_directories()
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return settings, engine, TestingSession


def test_pdf_validation_rejects_empty_and_non_pdf() -> None:
    try:
        validate_pdf_bytes(b"")
        raise AssertionError("Expected PDFValidationError for empty bytes")
    except PDFValidationError:
        pass

    try:
        validate_pdf_bytes(b"NOT_A_PDF_HEADER")
        raise AssertionError("Expected PDFValidationError for invalid header")
    except PDFValidationError:
        pass

    assert sanitize_filename("../../etc/passwd") == "passwd"


def test_ingestion_renders_pages_detects_duplicates_and_handles_corrupted_pdf(tmp_path: Path) -> None:
    settings, engine, TestingSession = _setup_test_env(tmp_path)
    service = IngestionService(settings, PatramClient(settings))
    pdf_bytes = _make_sample_pdf_bytes(["Page 1: Eligibility CGPA >= 8.0", "Page 2: Deadline Oct 15"])

    with TestingSession() as db:
        doc, is_dup = service.ingest_pdf(
            db,
            filename="scholarship_notice.pdf",
            content=pdf_bytes,
            collection="scholarships",
            fixture_hints={
                1: {"headings": ["Eligibility"], "extracted_text": "CGPA >= 8.0"},
                2: {"headings": ["Timeline"], "extracted_text": "Deadline Oct 15"},
            },
        )
        assert is_dup is False
        assert doc.status == "indexed"
        assert doc.page_count == 2
        assert len(doc.pages) == 2
        assert doc.pages[0].is_simulated is True
        assert Path(doc.pages[0].image_path).exists()
        assert "Page 1" in doc.pages[0].plain_text_baseline

        # Duplicate upload returns same document
        dup_doc, is_dup2 = service.ingest_pdf(db, filename="copy.pdf", content=pdf_bytes)
        assert is_dup2 is True
        assert dup_doc.id == doc.id

        # Corrupted PDF with valid magic header marks document failed gracefully
        bad_doc, _ = service.ingest_pdf(db, filename="broken.pdf", content=b"%PDF-1.4\ncorrupted")
        assert bad_doc.status == "failed"
        assert bad_doc.error_message is not None

        # Delete removes file and rendered pages
        page_img = Path(doc.pages[0].image_path)
        service.delete_document(db, doc)
        assert not page_img.exists()

    engine.dispose()


def test_fastapi_upload_list_detail_and_health_endpoints(tmp_path: Path) -> None:
    settings, engine, TestingSession = _setup_test_env(tmp_path)

    def override_get_db():
        with TestingSession() as db:
            yield db

    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)
        health_resp = client.get("/api/v1/health")
        assert health_resp.status_code == 200
        health = health_resp.json()
        assert health["status"] == "healthy"
        assert health["patram"]["provider_mode"] == "fixture"
        assert health["patram"]["is_live_patram"] is False

        pdf_bytes = _make_sample_pdf_bytes(["Hostel Fee Table: INR 45,000"])
        upload_resp = client.post(
            "/api/v1/documents/upload",
            files={"file": ("hostel_fees.pdf", pdf_bytes, "application/pdf")},
            data={"collection": "hostel"},
        )
        assert upload_resp.status_code == 201
        uploaded = upload_resp.json()
        assert uploaded["is_duplicate"] is False
        doc_id = uploaded["document"]["id"]
        assert uploaded["document"]["page_count"] == 1

        list_resp = client.get("/api/v1/documents")
        assert list_resp.status_code == 200
        assert len(list_resp.json()) == 1

        detail_resp = client.get(f"/api/v1/documents/{doc_id}")
        assert detail_resp.status_code == 200
        assert len(detail_resp.json()["pages"]) == 1

        img_resp = client.get(f"/api/v1/documents/{doc_id}/pages/1/image")
        assert img_resp.status_code == 200
        assert img_resp.headers["content-type"] == "image/png"

        del_resp = client.delete(f"/api/v1/documents/{doc_id}")
        assert del_resp.status_code == 204
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
