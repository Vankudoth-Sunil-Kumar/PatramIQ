"""Hybrid dense + BM25 retriever with Reciprocal Rank Fusion (RRF)."""

from __future__ import annotations

import hashlib
import math
import re
import time
from dataclasses import dataclass
from typing import Sequence

import numpy as np
from rank_bm25 import BM25Okapi

from app.retrieval.chunker import PageChunk


_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "did", "do",
    "does", "for", "from", "had", "has", "have", "how", "if", "in", "into",
    "is", "it", "its", "of", "on", "or", "that", "the", "their", "this",
    "to", "was", "were", "what", "when", "where", "which", "who", "will",
    "with", "would",
})


def _tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenizer with stopword removal for BM25 and hashing."""
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    filtered = [t for t in tokens if t not in _STOPWORDS and len(t) > 1]
    return filtered or tokens


class HashedDenseEncoder:
    """Deterministic, zero-download dense vector encoder using signed feature hashing.

    Used as an offline/laptop-safe dense embedding backend when SentenceTransformers
    is not enabled or unavailable. Produces L2-normalized vectors for cosine similarity.
    """

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        matrix = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row_idx, text in enumerate(texts):
            tokens = _tokenize(text)
            if not tokens:
                continue
            # Unigrams + bigrams for better phrase matching
            grams = tokens + [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
            for gram in grams:
                digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest()
                val = int.from_bytes(digest, "little")
                bucket = val % self.dim
                sign = 1.0 if ((val >> 16) & 1) == 0 else -1.0
                matrix[row_idx, bucket] += sign
            norm = float(np.linalg.norm(matrix[row_idx]))
            if norm > 0:
                matrix[row_idx] /= norm
        return matrix


@dataclass(frozen=True)
class RetrievedChunk:
    """A retrieved chunk with dense, BM25, and fused hybrid scores."""

    chunk: PageChunk
    hybrid_score: float
    dense_score: float
    bm25_score: float
    rank: int


class HybridRetriever:
    """Combines dense cosine similarity and BM25 lexical matching via RRF + score blend."""

    def __init__(
        self,
        chunks: list[PageChunk],
        encoder: HashedDenseEncoder | None = None,
    ) -> None:
        self.chunks = chunks
        self.encoder = encoder or HashedDenseEncoder()
        self._tokenized_corpus = [_tokenize(c.content) for c in chunks]
        self._bm25 = BM25Okapi(self._tokenized_corpus) if chunks else None
        self._embeddings = (
            self.encoder.encode([c.content for c in chunks])
            if chunks
            else np.zeros((0, self.encoder.dim), dtype=np.float32)
        )

    def search(
        self,
        query: str,
        top_k: int = 5,
        top_k_dense: int = 10,
        top_k_bm25: int = 10,
        document_ids: set[str] | None = None,
        collection: str | None = None,
    ) -> tuple[list[RetrievedChunk], float]:
        """Search indexed chunks and return `(results, latency_ms)`."""
        start = time.perf_counter()
        if not self.chunks or not query.strip():
            return [], (time.perf_counter() - start) * 1000.0

        eligible_indices = [
            i
            for i, c in enumerate(self.chunks)
            if (document_ids is None or c.document_id in document_ids)
            and (collection is None or c.collection == collection)
        ]
        if not eligible_indices:
            return [], (time.perf_counter() - start) * 1000.0

        query_vec = self.encoder.encode([query])[0]
        dense_sims = self._embeddings @ query_vec

        query_tokens = _tokenize(query)
        query_token_set = set(query_tokens)
        bm25_raw = (
            self._bm25.get_scores(query_tokens)
            if self._bm25 is not None and query_tokens
            else np.zeros(len(self.chunks), dtype=np.float32)
        )
        # Saturating normalization avoids inflating weak single-term matches to 1.0
        bm25_norm = np.where(
            bm25_raw > 0,
            bm25_raw / (bm25_raw + 4.0),
            0.0,
        ).astype(np.float32)

        # Rank within eligible subset
        dense_ranked = sorted(
            eligible_indices, key=lambda i: float(dense_sims[i]), reverse=True
        )[:top_k_dense]
        bm25_ranked = sorted(
            eligible_indices, key=lambda i: float(bm25_norm[i]), reverse=True
        )[:top_k_bm25]

        rrf_k = 60.0
        rrf_scores: dict[int, float] = {}
        for rank_pos, idx in enumerate(dense_ranked, start=1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + 1.0 / (rrf_k + rank_pos)
        for rank_pos, idx in enumerate(bm25_ranked, start=1):
            rrf_scores[idx] = rrf_scores.get(idx, 0.0) + 1.0 / (rrf_k + rank_pos)

        # Blend dense cosine, saturating BM25, query-term coverage, and RRF
        max_rrf = 2.0 / (rrf_k + 1.0)
        scored: list[tuple[int, float]] = []
        for idx in rrf_scores:
            d_score = max(0.0, float(dense_sims[idx]))
            b_score = max(0.0, float(bm25_norm[idx]))
            rrf_norm = rrf_scores[idx] / max_rrf
            chunk_tokens = set(self._tokenized_corpus[idx])
            coverage = (
                len(query_token_set & chunk_tokens) / len(query_token_set)
                if query_token_set
                else 0.0
            )
            if d_score == 0.0 and b_score == 0.0:
                combined = 0.0
            else:
                combined = (
                    0.40 * d_score
                    + 0.30 * b_score
                    + 0.20 * coverage
                    + 0.10 * rrf_norm
                )
            scored.append((idx, round(min(1.0, max(0.0, combined)), 4)))

        scored.sort(key=lambda item: item[1], reverse=True)
        results = [
            RetrievedChunk(
                chunk=self.chunks[idx],
                hybrid_score=score,
                dense_score=round(max(0.0, float(dense_sims[idx])), 4),
                bm25_score=round(max(0.0, float(bm25_norm[idx])), 4),
                rank=pos,
            )
            for pos, (idx, score) in enumerate(scored[:top_k], start=1)
        ]
        latency_ms = (time.perf_counter() - start) * 1000.0
        return results, latency_ms
