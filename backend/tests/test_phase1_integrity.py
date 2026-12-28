"""Phase 1 regression tests: ground-truth isolation, baseline parity, and full metrics."""

from pathlib import Path
import sys
from unittest.mock import patch

from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import Settings
from app.database.session import Base, create_db_engine
from app.evaluation.runner import run_benchmark_comparison
from app.schemas.patram import PatramPageExtraction


def test_live_mode_never_passes_fixture_hint(tmp_path: Path) -> None:
    """Verify ground-truth fixture_extraction is strictly isolated from live Patram calls."""
    settings = Settings(
        patram_mode="vllm_openai",
        database_url=f"sqlite:///{tmp_path / 'iso.db'}",
        upload_dir=tmp_path / "uploads",
        rendered_pages_dir=tmp_path / "pages",
        index_dir=tmp_path / "index",
    )
    settings.ensure_directories()
    benchmark_path = REPO_ROOT / "data" / "evaluation" / "patramiq_benchmark_v1.json"

    observed_hints: list[object] = []

    def fake_extract(self, image_path, document_id, page_number, prompt="", fixture_hint=None):
        observed_hints.append(fixture_hint)
        return PatramPageExtraction(
            document_id=document_id,
            page_number=page_number,
            model_id=settings.patram_model_id,
            provider_mode="vllm_openai",
            is_simulated=False,
            extracted_text="Stub live response",
        )

    with patch("app.services.patram_client.PatramClient.extract_page", new=fake_extract):
        report = run_benchmark_comparison(
            benchmark_path=benchmark_path,
            settings=settings,
            work_dir=tmp_path / "work",
        )

    assert len(observed_hints) > 0
    assert all(h is None for h in observed_hints)
    assert report["is_simulated_patram"] is False
    assert report["patram"]["pipeline_name"] == "patram_1_5_live"


def test_phase1_extended_metrics_and_hardware_metadata(tmp_path: Path) -> None:
    settings = Settings(
        patram_mode="fixture",
        database_url=f"sqlite:///{tmp_path / 'meta.db'}",
        upload_dir=tmp_path / "uploads",
        rendered_pages_dir=tmp_path / "pages",
        index_dir=tmp_path / "index",
    )
    settings.ensure_directories()
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine)

    benchmark_path = REPO_ROOT / "data" / "evaluation" / "patramiq_benchmark_v1.json"
    with TestingSession() as db:
        report = run_benchmark_comparison(
            benchmark_path=benchmark_path,
            settings=settings,
            db=db,
            work_dir=tmp_path / "work",
        )

    hw = report["hardware_and_provenance"]
    assert hw["model_id"] == "bharatgenai/Patram1.5-7B"
    assert len(hw["dataset_sha256"]) == 64
    assert hw["num_questions"] == 32

    m = report["baseline"]["metrics"]
    for required_key in (
        "precision_at_k",
        "ndcg_at_k",
        "exact_match",
        "token_f1",
        "citation_precision",
        "citation_recall",
        "unanswerable_abstention_accuracy",
        "false_abstention_rate",
        "coverage",
        "selective_risk",
    ):
        assert required_key in m
    engine.dispose()
