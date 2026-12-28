"""Tests for Milestone 4: Grounded Q&A, abstention, cross-doc comparison, and dashboard stats."""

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


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_ask_abstention_conflict_compare_and_dashboard_stats(tmp_path: Path) -> None:
    db_path = tmp_path / "qa_test.db"
    settings = Settings(
        patram_mode="fixture",
        database_url=f"sqlite:///{db_path}",
        upload_dir=tmp_path / "uploads",
        rendered_pages_dir=tmp_path / "pages",
        index_dir=tmp_path / "index",
        abstention_min_score=0.22,
    )
    settings.ensure_directories()
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    service = IngestionService(settings, PatramClient(settings))
    with TestingSession() as db:
        doc1, _ = service.ingest_pdf(
            db,
            filename="scholarship_notice_2025.pdf",
            content=_make_pdf("Notice 2025"),
            collection="scholarships",
            fixture_hints={
                1: {
                    "headings": ["Scholarship Eligibility 2025"],
                    "extracted_text": "Minimum CGPA required is 8.0 and annual family income must be below INR 4,50,000.",
                }
            },
        )
        doc2, _ = service.ingest_pdf(
            db,
            filename="scholarship_notice_2026.pdf",
            content=_make_pdf("Notice 2026"),
            collection="scholarships",
            fixture_hints={
                1: {
                    "headings": ["Scholarship Eligibility 2026"],
                    "extracted_text": "Minimum CGPA required is 8.5 and annual family income must be below INR 6,00,000.",
                }
            },
        )
        doc1_id, doc2_id = doc1.id, doc2.id

    def override_get_db():
        with TestingSession() as db:
            yield db

    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app)

        # 1. Grounded question with conflict detection across 2 documents
        ask_resp = client.post(
            "/api/v1/ask",
            json={"question": "What is the minimum CGPA and income limit for the scholarship?"},
        )
        assert ask_resp.status_code == 200
        ask_data = ask_resp.json()
        assert ask_data["abstained"] is False
        assert ask_data["has_conflicts"] is True
        assert len(ask_data["citations"]) >= 2
        assert ask_data["citations"][0]["page_number"] == 1

        # 2. Unanswerable question triggers explicit abstention
        abstain_resp = client.post(
            "/api/v1/ask",
            json={"question": "What is the orbital velocity of Mars around Jupiter?"},
        )
        assert abstain_resp.status_code == 200
        abstain_data = abstain_resp.json()
        assert abstain_data["abstained"] is True
        assert abstain_data["evidence_sufficiency"] == "insufficient"
        assert abstain_data["citations"] == []

        # 3. Cross-document comparison detects numeric conflict
        cmp_resp = client.post(
            "/api/v1/compare",
            json={
                "topic": "scholarship minimum CGPA and income limit",
                "document_ids": [doc1_id, doc2_id],
            },
        )
        assert cmp_resp.status_code == 200
        cmp_data = cmp_resp.json()
        assert cmp_data["conflict_detected"] is True
        assert len(cmp_data["rows"]) == 2

        # 4. Dashboard stats reflect real DB values
        stats_resp = client.get("/api/v1/dashboard/stats")
        assert stats_resp.status_code == 200
        stats = stats_resp.json()
        assert stats["total_documents"] == 2
        assert stats["indexed_documents"] == 2
        assert stats["total_pages"] == 2
        assert stats["total_chunks"] == 2
        assert stats["total_queries"] == 2
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
