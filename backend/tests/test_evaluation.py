"""Tests for Milestone 5: 32-question evaluation suite and baseline comparison."""

from pathlib import Path
import sys

from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import Settings
from app.database.session import Base, create_db_engine
from app.evaluation.runner import run_benchmark_comparison


def test_benchmark_comparison_runs_and_persists_metrics(tmp_path: Path) -> None:
    db_path = tmp_path / "eval_test.db"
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

    benchmark_path = REPO_ROOT / "data" / "evaluation" / "patramiq_benchmark_v1.json"
    with TestingSession() as db:
        report = run_benchmark_comparison(
            benchmark_path=benchmark_path,
            settings=settings,
            db=db,
            work_dir=tmp_path / "eval_work",
        )

    b = report["baseline"]["metrics"]
    p = report["patram"]["metrics"]
    assert b["total_questions"] == 32
    assert p["total_questions"] == 32
    assert p["recall_at_k"] >= b["recall_at_k"]
    assert p["answer_accuracy"] >= b["answer_accuracy"]
    assert p["abstention_accuracy"] >= 0.8
    engine.dispose()
