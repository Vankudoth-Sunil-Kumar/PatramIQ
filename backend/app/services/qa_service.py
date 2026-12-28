"""Evidence-grounded Q&A, abstention, and cross-document comparison services."""

from __future__ import annotations

import json
import re
import time
from collections import Counter

import httpx
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.document import Document
from app.models.retrieval import DocumentChunk, QueryHistory
from app.retrieval.chunker import chunk_from_orm_row
from app.retrieval.retriever import HybridRetriever, RetrievedChunk
from app.schemas.qa import (
    AskRequest,
    AskResponse,
    Citation,
    CompareRequest,
    CompareResponse,
    ComparisonRow,
)


def _extract_numbers(text: str) -> list[str]:
    """Extract numeric tokens (amounts, percentages, CGPAs, years) for conflict checks."""
    return re.findall(r"\b\d[\d,]*(?:\.\d+)?%?\b", text)


def _detect_conflicts(results: list[RetrievedChunk]) -> bool:
    """Detect whether distinct documents report differing numeric values for the query."""
    if len(results) < 2:
        return False
    nums_by_doc: dict[str, set[str]] = {}
    for item in results:
        doc_id = item.chunk.document_id
        nums = set(_extract_numbers(item.chunk.content))
        if nums:
            nums_by_doc.setdefault(doc_id, set()).update(nums)
    if len(nums_by_doc) < 2:
        return False
    doc_sets = list(nums_by_doc.values())
    first = doc_sets[0]
    return any(other != first for other in doc_sets[1:])


def _synthesize_extractive_answer(
    question: str,
    results: list[RetrievedChunk],
    has_conflicts: bool,
) -> str:
    """Build a strictly evidence-grounded answer from retrieved chunks with inline citations."""
    lines: list[str] = []
    if has_conflicts:
        lines.append(
            "Conflicting figures or statements were found across the retrieved documents:"
        )
    else:
        lines.append("Based on the retrieved document evidence:")

    seen_excerpts: set[str] = set()
    for item in results[:4]:
        chunk = item.chunk
        snippet = " ".join(chunk.content.strip().split())
        if len(snippet) > 360:
            snippet = snippet[:357] + "..."
        if snippet in seen_excerpts:
            continue
        seen_excerpts.add(snippet)
        sim_tag = " [Fixture]" if chunk.is_simulated else ""
        lines.append(
            f"- {snippet} ({chunk.document_name}, p. {chunk.page_number}{sim_tag})"
        )
    return "\n".join(lines)


class QAService:
    """Executes hybrid retrieval, abstention checks, grounded answering, and comparison."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _load_retriever(self, db: Session) -> HybridRetriever:
        rows = db.query(DocumentChunk).all()
        chunks = [chunk_from_orm_row(r) for r in rows]
        return HybridRetriever(chunks)

    def ask(self, db: Session, request: AskRequest, persist: bool = True) -> AskResponse:
        """Answer a natural-language question using only retrieved document evidence."""
        total_start = time.perf_counter()
        retriever = self._load_retriever(db)
        doc_filter = set(request.document_ids) if request.document_ids else None
        top_k = request.top_k or self.settings.top_k_final

        results, retrieval_ms = retriever.search(
            query=request.question,
            top_k=top_k,
            top_k_dense=self.settings.top_k_dense,
            top_k_bm25=self.settings.top_k_bm25,
            document_ids=doc_filter,
            collection=request.collection,
        )

        top_score = results[0].hybrid_score if results else 0.0
        if not results or top_score < self.settings.abstention_min_score:
            total_ms = (time.perf_counter() - total_start) * 1000.0
            reason = (
                "No indexed document chunks matched the query."
                if not results
                else f"Top retrieval relevance ({top_score:.2f}) is below abstention threshold ({self.settings.abstention_min_score:.2f})."
            )
            response = AskResponse(
                question=request.question,
                answer=(
                    "Not found in the uploaded documents. Insufficient supporting evidence "
                    "was retrieved to answer this question reliably."
                ),
                abstained=True,
                abstention_reason=reason,
                confidence=round(top_score, 4),
                evidence_sufficiency="insufficient",
                has_conflicts=False,
                citations=[],
                retrieval_latency_ms=round(retrieval_ms, 2),
                total_latency_ms=round(total_ms, 2),
            )
            if persist:
                self._save_history(db, response)
            return response

        # Keep only citations above half the abstention threshold (or at least top 1)
        relevant = [
            r for r in results if r.hybrid_score >= (self.settings.abstention_min_score * 0.6)
        ] or [results[0]]

        has_conflicts = _detect_conflicts(relevant)
        sufficiency = (
            "sufficient" if top_score >= 0.35 else "partial"
        )

        answer_text = self._generate_grounded_answer(request.question, relevant, has_conflicts)
        citations = [
            Citation(
                document_id=r.chunk.document_id,
                document_name=r.chunk.document_name,
                page_number=r.chunk.page_number,
                chunk_id=r.chunk.chunk_id,
                section_heading=r.chunk.section_heading,
                excerpt=r.chunk.content[:500],
                hybrid_score=r.hybrid_score,
                dense_score=r.dense_score,
                bm25_score=r.bm25_score,
                is_simulated=r.chunk.is_simulated,
            )
            for r in relevant
        ]
        total_ms = (time.perf_counter() - total_start) * 1000.0
        response = AskResponse(
            question=request.question,
            answer=answer_text,
            abstained=False,
            abstention_reason=None,
            confidence=round(top_score, 4),
            evidence_sufficiency=sufficiency,  # type: ignore[arg-type]
            has_conflicts=has_conflicts,
            citations=citations,
            retrieval_latency_ms=round(retrieval_ms, 2),
            total_latency_ms=round(total_ms, 2),
        )
        if persist:
            self._save_history(db, response)
        return response

    def _generate_grounded_answer(
        self,
        question: str,
        results: list[RetrievedChunk],
        has_conflicts: bool,
    ) -> str:
        mode = self.settings.answer_generator_mode
        if mode in ("openai_compatible", "patram_vllm"):
            base_url = (
                self.settings.answer_api_base_url
                if mode == "openai_compatible"
                else self.settings.patram_api_base_url
            )
            api_key = (
                self.settings.answer_api_key
                if mode == "openai_compatible"
                else self.settings.patram_api_key
            )
            model_name = (
                self.settings.answer_model_name
                if mode == "openai_compatible"
                else self.settings.patram_model_id
            )
            if base_url and model_name:
                try:
                    context_block = "\n\n".join(
                        f"[{r.chunk.document_name}, p. {r.chunk.page_number}]\n{r.chunk.content}"
                        for r in results
                    )
                    headers = {"Content-Type": "application/json"}
                    if api_key:
                        headers["Authorization"] = f"Bearer {api_key}"
                    payload = {
                        "model": model_name,
                        "messages": [
                            {
                                "role": "system",
                                "content": (
                                    "Answer ONLY using the provided document excerpts. "
                                    "Cite every claim with (DocumentName, p. PageNumber). "
                                    "If sources conflict, report both explicitly. "
                                    "If insufficient, reply 'Not found in the uploaded documents.'"
                                ),
                            },
                            {
                                "role": "user",
                                "content": f"Question: {question}\n\nEvidence:\n{context_block}",
                            },
                        ],
                        "temperature": 0.0,
                        "max_tokens": 512,
                    }
                    with httpx.Client(timeout=30.0) as client:
                        resp = client.post(
                            f"{base_url.rstrip('/')}/chat/completions",
                            headers=headers,
                            json=payload,
                        )
                        resp.raise_for_status()
                        return resp.json()["choices"][0]["message"]["content"].strip()
                except Exception:
                    pass
        return _synthesize_extractive_answer(question, results, has_conflicts)

    def _save_history(self, db: Session, response: AskResponse) -> None:
        db.add(
            QueryHistory(
                question=response.question,
                answer=response.answer,
                abstained=response.abstained,
                confidence=response.confidence,
                citations_json=json.dumps(
                    [c.model_dump() for c in response.citations], ensure_ascii=False
                ),
                latency_ms=response.total_latency_ms,
            )
        )
        db.commit()

    def compare_documents(self, db: Session, request: CompareRequest) -> CompareResponse:
        """Compare multiple documents on a specific topic with page-level traceability."""
        retriever = self._load_retriever(db)
        rows: list[ComparisonRow] = []
        number_sets: list[set[str]] = []
        term_counter: Counter[str] = Counter()

        docs = db.query(Document).filter(Document.id.in_(request.document_ids)).all()
        doc_map = {d.id: d for d in docs}

        for doc_id in request.document_ids:
            if doc_id not in doc_map:
                continue
            results, _ = retriever.search(
                query=request.topic,
                top_k=1,
                document_ids={doc_id},
            )
            if not results:
                continue
            best = results[0]
            nums = _extract_numbers(best.chunk.content)
            if nums:
                number_sets.append(set(nums))
            words = {
                w
                for w in re.findall(r"[a-z]{4,}", best.chunk.content.lower())
            }
            for w in words:
                term_counter[w] += 1
            rows.append(
                ComparisonRow(
                    document_id=doc_id,
                    document_name=best.chunk.document_name,
                    page_number=best.chunk.page_number,
                    section_heading=best.chunk.section_heading,
                    extracted_evidence=best.chunk.content[:600],
                    key_numbers=nums[:8],
                    relevance_score=best.hybrid_score,
                )
            )

        conflict_detected = len(number_sets) >= 2 and any(
            s != number_sets[0] for s in number_sets[1:]
        )
        conflict_summary = (
            "Numeric values differ across compared documents; review page citations carefully."
            if conflict_detected
            else "No numeric contradictions detected across compared passages."
        )
        repeated = [
            term for term, count in term_counter.most_common(10) if count >= 2
        ]
        return CompareResponse(
            topic=request.topic,
            rows=rows,
            conflict_detected=conflict_detected,
            conflict_summary=conflict_summary,
            repeated_terms=repeated,
        )
