"""Unit tests for Milestone 3: page-aware chunking and hybrid retrieval."""

from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.retrieval.chunker import chunk_extracted_page
from app.retrieval.retriever import HybridRetriever


def test_chunker_preserves_atomic_tables_and_metadata() -> None:
    chunks = chunk_extracted_page(
        document_id="doc-1",
        document_name="scholarship_2026.pdf",
        collection="scholarships",
        page_number=2,
        headings=["Fee Waiver Schedule"],
        extracted_text="Students with CGPA above 8.5 receive a full tuition waiver.",
        tables=[
            {
                "title": "Waiver Tiers",
                "headers": ["CGPA", "Waiver"],
                "rows": [["9.0+", "100%"], ["8.5-8.99", "75%"]],
                "markdown": "",
            }
        ],
        structured_fields={"deadline": "2026-10-15"},
        is_simulated=True,
        max_chars=500,
    )
    assert len(chunks) == 3
    assert chunks[0].chunk_type == "text"
    assert chunks[1].chunk_type == "table"
    assert "100%" in chunks[1].content
    assert "75%" in chunks[1].content  # Table not split
    assert chunks[2].chunk_type == "structured"
    assert all(c.page_number == 2 and c.document_id == "doc-1" for c in chunks)


def test_hybrid_retriever_ranks_relevant_chunk_and_filters() -> None:
    c1 = chunk_extracted_page(
        document_id="doc-a",
        document_name="notice_a.pdf",
        collection="scholarships",
        page_number=1,
        headings=["Eligibility"],
        extracted_text="Applicants must have minimum CGPA 8.0 and family income below INR 4,50,000.",
        tables=[],
        structured_fields={},
    )
    c2 = chunk_extracted_page(
        document_id="doc-b",
        document_name="hostel_rules.pdf",
        collection="hostel",
        page_number=3,
        headings=["Curfew"],
        extracted_text="Hostel gates close at 11:00 PM on weekdays.",
        tables=[],
        structured_fields={},
    )
    retriever = HybridRetriever(c1 + c2)

    results, latency_ms = retriever.search("What is the minimum CGPA for scholarship eligibility?")
    assert latency_ms >= 0.0
    assert len(results) >= 1
    assert results[0].chunk.document_id == "doc-a"
    assert results[0].chunk.page_number == 1
    assert results[0].hybrid_score > 0.2

    # Collection filter restricts to hostel
    filtered, _ = retriever.search("minimum CGPA", collection="hostel")
    assert all(r.chunk.collection == "hostel" for r in filtered)

    # Unrelated query yields near-zero score
    unrelated, _ = retriever.search("quantum entanglement superconducting qubit")
    assert not unrelated or unrelated[0].hybrid_score < 0.18
