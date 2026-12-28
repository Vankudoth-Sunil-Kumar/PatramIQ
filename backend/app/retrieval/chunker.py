"""Page-aware chunking that preserves document/page provenance and atomic tables."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PageChunk:
    """A single retrieval chunk with strict page-level provenance."""

    chunk_id: str
    document_id: str
    document_name: str
    collection: str
    page_number: int
    chunk_index: int
    chunk_type: str  # "text" | "table" | "structured"
    section_heading: str
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)
    is_simulated: bool = False


def _split_text_with_overlap(text: str, max_chars: int, overlap_chars: int) -> list[str]:
    """Split text into overlapping segments respecting paragraph/sentence boundaries."""
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    step_overlap = min(overlap_chars, max_chars // 2)
    while start < len(cleaned):
        end = min(len(cleaned), start + max_chars)
        if end < len(cleaned):
            # Prefer breaking on paragraph or sentence boundary
            boundary = max(
                cleaned.rfind("\n\n", start, end),
                cleaned.rfind(". ", start, end),
                cleaned.rfind("\n", start, end),
            )
            if boundary > start + (max_chars // 3):
                end = boundary + 1
        segment = cleaned[start:end].strip()
        if segment:
            chunks.append(segment)
        if end >= len(cleaned):
            break
        start = max(start + 1, end - step_overlap)
    return chunks


def _format_table_block(table: dict[str, Any]) -> str:
    """Format a PatramTable dict into an atomic, searchable text/markdown block."""
    title = (table.get("title") or "").strip()
    markdown = (table.get("markdown") or "").strip()
    if markdown:
        return f"Table: {title}\n{markdown}" if title else markdown

    headers = [str(h) for h in table.get("headers", [])]
    rows = table.get("rows", [])
    lines: list[str] = []
    if title:
        lines.append(f"Table: {title}")
    if headers:
        lines.append("| " + " | ".join(headers) + " |")
        lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for row in rows:
        lines.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(lines).strip()


def chunk_extracted_page(
    document_id: str,
    document_name: str,
    collection: str,
    page_number: int,
    headings: list[str],
    extracted_text: str,
    tables: list[dict[str, Any]],
    structured_fields: dict[str, Any],
    is_simulated: bool = False,
    max_chars: int = 1200,
    overlap_chars: int = 150,
) -> list[PageChunk]:
    """Convert a single Patram-extracted page into page-aware chunks.

    Tables are always kept intact as atomic chunks so row/column relationships
    are never destroyed.
    """
    primary_heading = headings[0] if headings else ""
    base_meta = {
        "headings": headings,
        "page_number": page_number,
        "is_simulated": is_simulated,
    }
    chunks: list[PageChunk] = []
    idx = 0

    for text_seg in _split_text_with_overlap(extracted_text, max_chars, overlap_chars):
        prefix = f"[{primary_heading}] " if primary_heading else ""
        chunks.append(
            PageChunk(
                chunk_id=f"{document_id}:p{page_number}:c{idx}",
                document_id=document_id,
                document_name=document_name,
                collection=collection,
                page_number=page_number,
                chunk_index=idx,
                chunk_type="text",
                section_heading=primary_heading,
                content=f"{prefix}{text_seg}",
                metadata=base_meta,
                is_simulated=is_simulated,
            )
        )
        idx += 1

    for table in tables:
        table_text = _format_table_block(table)
        if table_text:
            table_title = (table.get("title") or primary_heading).strip()
            chunks.append(
                PageChunk(
                    chunk_id=f"{document_id}:p{page_number}:c{idx}",
                    document_id=document_id,
                    document_name=document_name,
                    collection=collection,
                    page_number=page_number,
                    chunk_index=idx,
                    chunk_type="table",
                    section_heading=table_title,
                    content=table_text,
                    metadata={**base_meta, "table": True},
                    is_simulated=is_simulated,
                )
            )
            idx += 1

    if structured_fields:
        kv_lines = [f"{k}: {v}" for k, v in structured_fields.items()]
        chunks.append(
            PageChunk(
                chunk_id=f"{document_id}:p{page_number}:c{idx}",
                document_id=document_id,
                document_name=document_name,
                collection=collection,
                page_number=page_number,
                chunk_index=idx,
                chunk_type="structured",
                section_heading=primary_heading or "Structured Fields",
                content="Structured Fields:\n" + "\n".join(kv_lines),
                metadata={**base_meta, "structured_fields": structured_fields},
                is_simulated=is_simulated,
            )
        )

    return chunks


def chunk_from_orm_row(row: Any) -> PageChunk:
    """Convert a `DocumentChunk` ORM row into a `PageChunk` dataclass."""
    return PageChunk(
        chunk_id=row.id,
        document_id=row.document_id,
        document_name=row.document_name,
        collection=row.collection,
        page_number=row.page_number,
        chunk_index=row.chunk_index,
        chunk_type=row.chunk_type,
        section_heading=row.section_heading,
        content=row.content,
        metadata=json.loads(row.metadata_json or "{}"),
        is_simulated=row.is_simulated,
    )
