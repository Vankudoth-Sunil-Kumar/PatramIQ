"""Reproducible evaluation runner comparing Plain-Text Baseline vs Patram 1.5."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import math
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pymupdf as fitz
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.retrieval import EvaluationRun
from app.retrieval.chunker import PageChunk, chunk_extracted_page
from app.retrieval.retriever import HybridRetriever
from app.services.patram_client import PatramClient


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _token_f1(pred: str, ref: str) -> float:
    p_toks = _tokens(pred)
    r_toks = _tokens(ref)
    if not p_toks or not r_toks:
        return 0.0
    common = 0
    r_counts: dict[str, int] = {}
    for t in r_toks:
        r_counts[t] = r_counts.get(t, 0) + 1
    for t in p_toks:
        if r_counts.get(t, 0) > 0:
            common += 1
            r_counts[t] -= 1
    if common == 0:
        return 0.0
    prec = common / len(p_toks)
    rec = common / len(r_toks)
    return round(2 * prec * rec / (prec + rec), 4)


def _collect_hardware_metadata(settings: Settings, dataset_path: Path, num_questions: int) -> dict[str, Any]:
    """Collect honest runtime hardware, package, and dataset provenance metadata."""
    gpu_model = None
    gpu_vram_gb = None
    cuda_version = None
    torch_version = None
    transformers_version = None

    try:
        import torch

        torch_version = torch.__version__
        cuda_version = torch.version.cuda
        if torch.cuda.is_available():
            gpu_model = torch.cuda.get_device_name(0)
            gpu_vram_gb = round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 2)
    except Exception:
        pass

    try:
        transformers_version = importlib.metadata.version("transformers")
    except Exception:
        transformers_version = None

    dataset_hash = hashlib.sha256(dataset_path.read_bytes()).hexdigest()
    return {
        "model_id": settings.patram_model_id,
        "inference_backend": settings.patram_mode,
        "gpu_model": gpu_model,
        "gpu_vram_gb": gpu_vram_gb,
        "cuda_version": cuda_version,
        "torch_version": torch_version,
        "transformers_version": transformers_version,
        "quantization": "none (bfloat16)" if settings.patram_mode != "fixture" else "n/a (fixture)",
        "dataset_sha256": dataset_hash,
        "num_questions": num_questions,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


def _build_full_synthetic_pdf(pages: list[dict[str, Any]]) -> bytes:
    """Render full synthetic page content (headings, prose, tables) into a PDF.

    Both Plain-Text Baseline and Patram 1.5 receive this identical PDF so the
    comparison is strictly fair with zero artificial baseline handicap.
    """
    doc = fitz.open()
    for p in pages:
        page = doc.new_page()
        ext = p.get("fixture_extraction", {})
        lines: list[str] = []
        if ext.get("headings"):
            lines.append(" | ".join(ext["headings"]))
            lines.append("")
        lines.append(ext.get("extracted_text", p.get("pdf_text", "")))
        for tbl in ext.get("tables", []):
            lines.append("")
            if tbl.get("title"):
                lines.append(f"TABLE: {tbl['title']}")
            if tbl.get("headers"):
                lines.append(" | ".join(tbl["headers"]))
            for row in tbl.get("rows", []):
                lines.append(" | ".join(row))
        page.insert_text((50, 60), "\n".join(lines), fontsize=10)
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
    precision_sum = 0.0
    mrr_sum = 0.0
    ndcg_sum = 0.0
    answer_hits = 0
    exact_match_hits = 0
    f1_sum = 0.0
    cit_correct_hits = 0
    cit_prec_sum = 0.0
    cit_rec_sum = 0.0
    unans_abstain_correct = 0
    false_abstentions = 0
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

        retrieved_pages = [
            {"document": r.chunk.document_name, "page": r.chunk.page_number, "score": r.hybrid_score}
            for r in results
        ]
        retrieved_evidence = [r.chunk.content[:300] for r in results[:3]]
        predicted_answer = (
            "I could not find sufficient evidence in the uploaded document to answer this question."
            if abstained
            else " ".join(r.chunk.content for r in results[:2])[:500]
        )

        is_answerable = bool(q["answerable"])
        if is_answerable:
            answerable_total += 1
            src_doc = q["source_document"]
            src_page = q["source_page"]

            relevant_flags = [
                1 if (r.chunk.document_name == src_doc and r.chunk.page_number == src_page) else 0
                for r in results
            ]
            if any(relevant_flags):
                recall_hits += 1
                first_rank = relevant_flags.index(1) + 1
                mrr_sum += 1.0 / first_rank
                ndcg_sum += 1.0 / math.log2(first_rank + 1)
            precision_sum += sum(relevant_flags) / max(1, len(results))

            if not abstained:
                combined_text = " ".join(r.chunk.content.lower() for r in results[:3])
                keywords = [kw.lower() for kw in q.get("expected_keywords", [])]
                ans_ok = all(kw in combined_text for kw in keywords) if keywords else True
                if ans_ok:
                    answer_hits += 1
                ref_ans = q.get("expected_answer", "")
                if ref_ans.lower() in combined_text:
                    exact_match_hits += 1
                f1_sum += _token_f1(predicted_answer, ref_ans)

                cited_top = results[:3]
                cit_matches = sum(
                    1
                    for r in cited_top
                    if r.chunk.document_name == src_doc and r.chunk.page_number == src_page
                )
                cit_ok = cit_matches > 0
                if cit_ok:
                    cit_correct_hits += 1
                cit_prec_sum += cit_matches / max(1, len(cited_top))
                cit_rec_sum += 1.0 if cit_ok else 0.0
            else:
                false_abstentions += 1
                ans_ok = False
                cit_ok = False
        else:
            unanswerable_total += 1
            if abstained:
                unans_abstain_correct += 1
            else:
                unsupported_answers += 1
            ans_ok = abstained
            cit_ok = abstained

        per_question.append(
            {
                "id": q["id"],
                "category": q["category"],
                "question": q["question"],
                "answerable": is_answerable,
                "reference_answer": q.get("expected_answer", ""),
                "predicted_answer": predicted_answer,
                "retrieved_evidence": retrieved_evidence,
                "retrieved_pages": retrieved_pages,
                "abstained": abstained,
                "top_score": round(top_score, 4),
                "answer_correct": ans_ok,
                "citation_correct": cit_ok,
                "latency_ms": round(e2e_ms, 3),
                "error": None,
            }
        )

    total_q = len(questions)
    answered_total = total_q - (false_abstentions + unans_abstain_correct)
    errors_among_answered = (answerable_total - false_abstentions - answer_hits) + unsupported_answers
    coverage = answered_total / max(1, total_q)
    selective_risk = errors_among_answered / max(1, answered_total)

    metrics = {
        "total_questions": total_q,
        "answerable_questions": answerable_total,
        "unanswerable_questions": unanswerable_total,
        "recall_at_k": round(recall_hits / max(1, answerable_total), 4),
        "precision_at_k": round(precision_sum / max(1, answerable_total), 4),
        "mrr": round(mrr_sum / max(1, answerable_total), 4),
        "ndcg_at_k": round(ndcg_sum / max(1, answerable_total), 4),
        "answer_accuracy": round(answer_hits / max(1, answerable_total), 4),
        "exact_match": round(exact_match_hits / max(1, answerable_total), 4),
        "token_f1": round(f1_sum / max(1, answerable_total), 4),
        "citation_precision": round(cit_prec_sum / max(1, answerable_total), 4),
        "citation_recall": round(cit_rec_sum / max(1, answerable_total), 4),
        "citation_correctness": round(cit_correct_hits / max(1, answerable_total), 4),
        "abstention_accuracy": round(
            ((answerable_total - false_abstentions) + unans_abstain_correct) / max(1, total_q), 4
        ),
        "unanswerable_abstention_accuracy": round(
            unans_abstain_correct / max(1, unanswerable_total), 4
        ),
        "false_abstention_rate": round(false_abstentions / max(1, answerable_total), 4),
        "unsupported_answer_rate": round(
            unsupported_answers / max(1, unanswerable_total), 4
        ),
        "coverage": round(coverage, 4),
        "selective_risk": round(selective_risk, 4),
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
    failed_pages: list[dict[str, Any]] = []

    for doc_idx, doc_spec in enumerate(dataset["documents"], start=1):
        doc_id = f"eval-doc-{doc_idx}"
        doc_name = doc_spec["filename"]
        collection = doc_spec["collection"]
        pdf_bytes = _build_full_synthetic_pdf(doc_spec["pages"])
        pdf_path = tmp_dir / doc_name
        pdf_path.write_bytes(pdf_bytes)

        pdf_doc = fitz.open(pdf_path)
        try:
            for page_spec in doc_spec["pages"]:
                pno = page_spec["page_number"]
                page = pdf_doc.load_page(pno - 1)

                # 1. Fair Baseline: plain-text extraction from the exact same PDF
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

                # 2. Patram 1.5 Pipeline: rendered PNG -> PatramClient (never pass fixture_hint in live mode!)
                pix = page.get_pixmap(dpi=150, alpha=False)
                img_path = tmp_dir / f"{doc_id}_p{pno}.png"
                pix.save(str(img_path))
                hint = page_spec["fixture_extraction"] if settings.patram_mode == "fixture" else None
                try:
                    extraction = patram_client.extract_page(
                        image_path=img_path,
                        document_id=doc_id,
                        page_number=pno,
                        fixture_hint=hint,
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
                except Exception as exc:
                    failed_pages.append({"document": doc_name, "page": pno, "error": str(exc)})
        finally:
            pdf_doc.close()

    baseline_res = _evaluate_pipeline("plain_text_baseline", baseline_chunks, questions, settings)
    patram_label = (
        "patram_1_5_fixture_sanity_check"
        if settings.patram_mode == "fixture"
        else "patram_1_5_live"
    )
    patram_res = _evaluate_pipeline(patram_label, patram_chunks, questions, settings)

    config_snapshot = {
        "patram_mode": settings.patram_mode,
        "top_k_final": settings.top_k_final,
        "abstention_min_score": settings.abstention_min_score,
        "chunk_max_chars": settings.chunk_max_chars,
    }
    hardware = _collect_hardware_metadata(settings, benchmark_path, len(questions))
    hardware["failed_pages"] = failed_pages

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
        "hardware_and_provenance": hardware,
        "is_simulated_patram": settings.patram_mode == "fixture",
        "baseline": baseline_res,
        "patram": patram_res,
    }
