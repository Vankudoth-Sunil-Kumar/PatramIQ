"""Reproducible evaluation runner comparing Plain-Text Baseline vs Patram 1.5."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import pymupdf as fitz
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.retrieval import EvaluationRun
from app.retrieval.chunker import PageChunk, chunk_extracted_page
from app.retrieval.retriever import HybridRetriever
from app.services.patram_client import PatramClient


def _build_synthetic_pdf(pages: list[dict[str, Any]]) -> bytes:
    """Create a synthetic PDF whose raw text layer reflects plain-text baseline."""
    doc = fitz.open()
    for p in pages:
        page = doc.new_page()
        page.insert_text((72, 72), p["pdf_text"])
    data = doc.tobytes()
    doc.close()
    return data


def _evaluate_pipeline(
    pipeline_name: str,
    chunks: list[PageChunk],
    questions: list[dict[str, Any]],
    settings: Settings,
) -> dict[str, Any]:
    """Run retrieval + abstention + citation verification on a fixed chunk set."""
    retriever = HybridRetriever(chunks)
    top_k = settings.top_k_final

    answerable_total = 0
    unanswerable_total = 0
    recall_hits = 0
    mrr_sum = 0.0
    answer_hits = 0
    citation_hits = 0
    abstention_correct = 0
    unsupported_answers = 0
    retrieval_latencies: list[float] = []
    e2e_latencies: list[float] = []
    per_question: list[dict[str, Any]] = []

    for q in questions:
        t0 = time.perf_counter()
        results, ret_ms = retriever.search(
            query=q["question"],
            top_k=top_k,
            top_k_dense=settings.top_k_dense,
            top_k_bm25=settings.top_k_bm25,
        )
        retrieval_latencies.append(ret_ms)

        top_score = results[0].hybrid_score if results else 0.0
        abstained = (not results) or (top_score < settings.abstention_min_score)
        e2e_ms = (time.perf_counter() - t0) * 1000.0
        e2e_latencies.append(e2e_ms)

        is_answerable = bool(q["answerable"])
        if is_answerable:
            answerable_total += 1
            src_doc = q["source_document"]
            src_page = q["source_page"]

            # Recall@K & MRR
            rank_found = None
            for idx, r in enumerate(results, start=1):
                if r.chunk.document_name == src_doc and r.chunk.page_number == src_page:
                    rank_found = idx
                    break
            if rank_found is not None:
                recall_hits += 1
                mrr_sum += 1.0 / rank_found

            if not abstained:
                abstention_correct += 1
                combined_text = " ".join(r.chunk.content.lower() for r in results[:3])
                keywords = [kw.lower() for kw in q.get("expected_keywords", [])]
                ans_ok = all(kw in combined_text for kw in keywords) if keywords else True
                if ans_ok:
                    answer_hits += 1
                cit_ok = any(
                    r.chunk.document_name == src_doc and r.chunk.page_number == src_page
                    for r in results[:3]
                )
                if cit_ok:
                    citation_hits += 1
            else:
                ans_ok = False
                cit_ok = False
        else:
            unanswerable_total += 1
            if abstained:
                abstention_correct += 1
            else:
                unsupported_answers += 1
            ans_ok = abstained
            cit_ok = abstained

        per_question.append(
            {
                "id": q["id"],
                "category": q["category"],
                "answerable": is_answerable,
                "abstained": abstained,
                "top_score": round(top_score, 4),
                "answer_correct": ans_ok,
                "citation_correct": cit_ok,
            }
        )

    total_q = len(questions)
    metrics = {
        "total_questions": total_q,
        "answerable_questions": answerable_total,
        "unanswerable_questions": unanswerable_total,
        "recall_at_k": round(recall_hits / max(1, answerable_total), 4),
        "mrr": round(mrr_sum / max(1, answerable_total), 4),
        "answer_accuracy": round(answer_hits / max(1, answerable_total), 4),
        "citation_correctness": round(citation_hits / max(1, answerable_total), 4),
        "abstention_accuracy": round(abstention_correct / max(1, total_q), 4),
        "unsupported_answer_rate": round(
            unsupported_answers / max(1, unanswerable_total), 4
        ),
        "avg_retrieval_latency_ms": round(
            sum(retrieval_latencies) / max(1, len(retrieval_latencies)), 3
        ),
        "avg_e2e_latency_ms": round(
            sum(e2e_latencies) / max(1, len(e2e_latencies)), 3
        ),
    }
    return {
        "pipeline_name": pipeline_name,
        "metrics": metrics,
        "per_question": per_question,
    }


def run_benchmark_comparison(
    benchmark_path: Path,
    settings: Settings,
    db: Session | None = None,
    work_dir: Path | None = None,
) -> dict[str, Any]:
    """Run fair Baseline vs Patram 1.5 evaluation on the fixed benchmark dataset."""
    dataset = json.loads(benchmark_path.read_text(encoding="utf-8"))
    questions = dataset["questions"]
    dataset_version = dataset["dataset_version"]

    tmp_dir = work_dir or (settings.index_dir / "eval_tmp")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    patram_client = PatramClient(settings)

    baseline_chunks: list[PageChunk] = []
    patram_chunks: list[PageChunk] = []

    for doc_idx, doc_spec in enumerate(dataset["documents"], start=1):
        doc_id = f"eval-doc-{doc_idx}"
        doc_name = doc_spec["filename"]
        collection = doc_spec["collection"]
        pdf_bytes = _build_synthetic_pdf(doc_spec["pages"])
        pdf_path = tmp_dir / doc_name
        pdf_path.write_bytes(pdf_bytes)

        pdf_doc = fitz.open(pdf_path)
        try:
            for page_spec in doc_spec["pages"]:
                pno = page_spec["page_number"]
                page = pdf_doc.load_page(pno - 1)

                # 1. Fair Baseline: plain-text extraction only (no structured tables/headings)
                plain_text = (page.get_text("text") or "").strip()
                baseline_chunks.extend(
                    chunk_extracted_page(
                        document_id=doc_id,
                        document_name=doc_name,
                        collection=collection,
                        page_number=pno,
                        headings=[],
                        extracted_text=plain_text,
                        tables=[],
                        structured_fields={},
                        is_simulated=False,
                        max_chars=settings.chunk_max_chars,
                        overlap_chars=settings.chunk_overlap_chars,
                    )
                )

                # 2. Patram 1.5 Pipeline: rendered PNG -> PatramClient -> structured chunks
                pix = page.get_pixmap(dpi=120, alpha=False)
                img_path = tmp_dir / f"{doc_id}_p{pno}.png"
                pix.save(str(img_path))
                extraction = patram_client.extract_page(
                    image_path=img_path,
                    document_id=doc_id,
                    page_number=pno,
                    fixture_hint=page_spec["fixture_extraction"],
                )
                patram_chunks.extend(
                    chunk_extracted_page(
                        document_id=doc_id,
                        document_name=doc_name,
                        collection=collection,
                        page_number=pno,
                        headings=extraction.headings,
                        extracted_text=extraction.extracted_text,
                        tables=[t.model_dump() for t in extraction.tables],
                        structured_fields=extraction.structured_fields,
                        is_simulated=extraction.is_simulated,
                        max_chars=settings.chunk_max_chars,
                        overlap_chars=settings.chunk_overlap_chars,
                    )
                )
        finally:
            pdf_doc.close()

    baseline_res = _evaluate_pipeline("plain_text_baseline", baseline_chunks, questions, settings)
    patram_label = (
        "patram_1_5_fixture" if settings.patram_mode == "fixture" else "patram_1_5_live"
    )
    patram_res = _evaluate_pipeline(patram_label, patram_chunks, questions, settings)

    config_snapshot = {
        "patram_mode": settings.patram_mode,
        "top_k_final": settings.top_k_final,
        "abstention_min_score": settings.abstention_min_score,
        "chunk_max_chars": settings.chunk_max_chars,
    }

    if db is not None:
        for res in (baseline_res, patram_res):
            db.add(
                EvaluationRun(
                    dataset_version=dataset_version,
                    pipeline_name=res["pipeline_name"],
                    config_json=json.dumps(config_snapshot),
                    metrics_json=json.dumps(res["metrics"]),
                    results_json=json.dumps(res["per_question"]),
                )
            )
        db.commit()

    return {
        "dataset_version": dataset_version,
        "config": config_snapshot,
        "is_simulated_patram": settings.patram_mode == "fixture",
        "baseline": baseline_res,
        "patram": patram_res,
    }
