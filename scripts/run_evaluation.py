"""One-command reproducible evaluation script for PatramIQ (Track 2: Read, Then Retrieve).

Usage:
    python scripts/run_evaluation.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = REPO_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings
from app.database.session import SessionLocal, init_db
from app.evaluation.runner import run_benchmark_comparison


def main() -> None:
    settings = get_settings()
    init_db()
    benchmark_path = REPO_ROOT / "data" / "evaluation" / "patramiq_benchmark_v1.json"

    with SessionLocal() as db:
        report = run_benchmark_comparison(
            benchmark_path=benchmark_path,
            settings=settings,
            db=db,
        )

    out_dir = REPO_ROOT / "experiments"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "latest_eval_report.json"
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")

    b = report["baseline"]["metrics"]
    p = report["patram"]["metrics"]

    print(f"\n=== PatramIQ Reproducible Evaluation ({report['dataset_version']}) ===")
    print(f"Patram Mode: {settings.patram_mode} (Simulated={report['is_simulated_patram']})")
    print(f"{'Metric':<30} | {'Baseline':>12} | {'Patram 1.5':>12}")
    print("-" * 60)
    for key in (
        "recall_at_k",
        "mrr",
        "answer_accuracy",
        "citation_correctness",
        "abstention_accuracy",
        "unsupported_answer_rate",
        "avg_retrieval_latency_ms",
        "avg_e2e_latency_ms",
    ):
        print(f"{key:<30} | {b[key]:>12} | {p[key]:>12}")
    print(f"\nSaved full report to: {out_file}")


if __name__ == "__main__":
    main()
