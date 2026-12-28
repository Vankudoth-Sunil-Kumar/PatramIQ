"""Tune ABSTENTION_MIN_SCORE on the separate dev split and verify on the benchmark."""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = REPO_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import Settings
from app.evaluation.runner import run_benchmark_comparison


def main() -> None:
    dev_path = REPO_ROOT / "data" / "evaluation" / "patramiq_dev_split.json"
    thresholds = [0.18, 0.25, 0.28, 0.32]

    print("=== Phase 4: Dev Split Abstention Threshold Sweep ===")
    print(f"{'Threshold':>10} | {'Ans Acc':>8} | {'Unans Abst':>10} | {'False Abst':>10} | {'Unsup Rate':>10}")
    print("-" * 60)
    for thresh in thresholds:
        settings = Settings(patram_mode="fixture", abstention_min_score=thresh)
        rep = run_benchmark_comparison(dev_path, settings)
        m = rep["patram"]["metrics"]
        print(
            f"{thresh:>10.2f} | {m['answer_accuracy']:>8.4f} | "
            f"{m['unanswerable_abstention_accuracy']:>10.4f} | "
            f"{m['false_abstention_rate']:>10.4f} | "
            f"{m['unsupported_answer_rate']:>10.4f}"
        )


if __name__ == "__main__":
    main()
