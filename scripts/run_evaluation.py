"""One-command reproducible evaluation script for PatramIQ (Track 2: Read, Then Retrieve).

Saves fixture sanity checks to `experiments/fixture_eval_report.json` and genuine
live Patram 1.5 runs to `experiments/live_eval_report.json`.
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
    out_name = (
        "fixture_eval_report.json"
        if report["is_simulated_patram"]
        else "live_eval_report.json"
    )
    out_file = out_dir / out_name
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")

    b = report["baseline"]["metrics"]
    p = report["patram"]["metrics"]

    print(f"\n=== PatramIQ Reproducible Evaluation ({report['dataset_version']}) ===")
    print(f"Patram Mode: {settings.patram_mode} (Simulated={report['is_simulated_patram']})")
    print(f"{'Metric':<34} | {'Baseline':>10} | {'Patram':>10}")
    print("-" * 62)
    for key in (
        "recall_at_k",
        "precision_at_k",
        "mrr",
        "ndcg_at_k",
        "answer_accuracy",
        "exact_match",
        "token_f1",
        "citation_correctness",
        "abstention_accuracy",
        "unanswerable_abstention_accuracy",
        "false_abstention_rate",
        "unsupported_answer_rate",
        "coverage",
        "selective_risk",
        "avg_retrieval_latency_ms",
    ):
        print(f"{key:<34} | {b[key]:>10} | {p[key]:>10}")
    print(f"\nSaved report to: {out_file}")


if __name__ == "__main__":
    main()
