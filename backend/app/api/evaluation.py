"""Evaluation benchmark and experiment history API endpoints."""

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.database.session import get_db
from app.evaluation.runner import run_benchmark_comparison
from app.models.retrieval import EvaluationRun

router = APIRouter(prefix="/api/v1/evaluation", tags=["evaluation"])

DEFAULT_BENCHMARK_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "evaluation"
    / "patramiq_benchmark_v1.json"
)
EXPERIMENTS_DIR = Path(__file__).resolve().parents[3] / "experiments"


@router.get("/reports")
def get_saved_reports() -> dict:
    """Return saved fixture and live evaluation reports without mixing them."""
    fixture_file = EXPERIMENTS_DIR / "fixture_eval_report.json"
    live_file = EXPERIMENTS_DIR / "live_eval_report.json"
    return {
        "fixture_report": (
            json.loads(fixture_file.read_text(encoding="utf-8"))
            if fixture_file.exists()
            else None
        ),
        "live_report": (
            json.loads(live_file.read_text(encoding="utf-8"))
            if live_file.exists()
            else None
        ),
    }


@router.post("/run")
def trigger_evaluation(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    """Run the reproducible Baseline vs Patram 1.5 benchmark comparison."""
    if not DEFAULT_BENCHMARK_PATH.exists():
        raise HTTPException(status_code=404, detail="Benchmark dataset file not found.")
    return run_benchmark_comparison(
        benchmark_path=DEFAULT_BENCHMARK_PATH,
        settings=settings,
        db=db,
    )


@router.get("/runs")
def list_evaluation_runs(
    limit: int = 20,
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return persisted evaluation experiment history."""
    rows = (
        db.query(EvaluationRun)
        .order_by(EvaluationRun.created_at.desc())
        .limit(min(max(limit, 1), 100))
        .all()
    )
    return [
        {
            "id": r.id,
            "dataset_version": r.dataset_version,
            "pipeline_name": r.pipeline_name,
            "config": json.loads(r.config_json or "{}"),
            "metrics": json.loads(r.metrics_json or "{}"),
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
