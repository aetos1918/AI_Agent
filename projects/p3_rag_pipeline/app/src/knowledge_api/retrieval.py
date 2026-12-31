"""
Retrieval engine: semantic (dense), BM25 (sparse), hybrid (RRF fusion).

Why three strategies?
  SEMANTIC — Finds conceptually related content even without exact keyword match.
              Fails on proper nouns, model numbers, exact version strings.
  BM25     — Exact keyword matching. Excels at proper nouns and technical terms.
              Fails on synonyms and paraphrases.
  HYBRID   — Reciprocal Rank Fusion (RRF) combines both. The 2023 BEIR benchmark
              shows hybrid consistently outperforms either alone by 5-15%.

BM25 Implementation:
  Pure Python, no external dependencies.
  Uses TF-IDF weighting with the classic BM25 k1=1.5, b=0.75 parameters.
  The index is an in-memory list of tokenised documents — fast enough for
  <100k chunks, which covers all practical use cases in this project.

Reranking:
  MOCK reranker uses keyword overlap scoring (no model, deterministic).
  Real cross-encoder reranking requires sentence-transformers (optional install).
  Reranking always uses the same interface so the mock is a valid substitute.

RRF (Reciprocal Rank Fusion):
  For rank r in result list, score = 1 / (k + r) where k=60 (standard default).
  Results from both retrievers are scored and merged.
  This is the standard hybrid fusion algorithm used by Qdrant, Elasticsearch, etc.
"""

from __future__ import annotations

import logging
import math
import re
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# BM25 hyper-parameters (industry standard defaults)
BM25_K1 = 1.5
BM25_B = 0.75
RRF_K = 60  # Reciprocal rank fusion constant


# ---------------------------------------------------------------------------
# Internal chunk representation (lightweight, no Pydantic for performance)
# ---------------------------------------------------------------------------


@dataclass
class InternalChunk:
    """Lightweight chunk representation stored in the retrieval engine."""

    chunk_id: str
    text: str
    source: str
    citation: str
    tokens: list[str] = field(default_factory=list)  # pre-tokenised for BM25


# ---------------------------------------------------------------------------
# BM25 Index
# ---------------------------------------------------------------------------


def _tokenise(text: str) -> list[str]:
    """Simple whitespace+punctuation tokeniser for BM25."""
    return re.findall(r"[a-z0-9]+", text.lower())


class BM25Index:
    """In-memory BM25 index for sparse keyword retrieval.

    BM25 formula:
      score(q, d) = sum_t IDF(t) * (tf(t,d) * (k1+1)) / (tf(t,d) + k1*(1-b+b*|d|/avgdl))

    Where:
      tf(t,d) = term frequency of t in document d
      IDF(t)  = log((N - df(t) + 0.5) / (df(t) + 0.5) + 1)
      |d|     = document length
      avgdl   = average document length
      k1=1.5, b=0.75 (standard defaults)
    """

    def __init__(self) -> None:
        self._chunks: list[InternalChunk] = []
        self._chunk_map: dict[str, int] = {}  # chunk_id → index
        self._df: Counter = Counter()  # document frequency per term
        self._avgdl: float = 0.0
        self._n: int = 0

    def add(self, chunk: InternalChunk) -> None:
        """Add a chunk to the BM25 index."""
        if not chunk.tokens:
            chunk.tokens = _tokenise(chunk.text)

        idx = len(self._chunks)
        self._chunks.append(chunk)
        self._chunk_map[chunk.chunk_id] = idx
        self._n += 1

        # Update document frequency
        for term in set(chunk.tokens):
            self._df[term] += 1

        # Recalculate average document length
        total = sum(len(c.tokens) for c in self._chunks)
        self._avgdl = total / self._n if self._n > 0 else 0

    def remove(self, chunk_id: str) -> bool:
        """Remove a chunk from the BM25 index (marks as deleted)."""
        idx = self._chunk_map.pop(chunk_id, None)
        if idx is None:
            return False
        chunk = self._chunks[idx]
        for term in set(chunk.tokens):
            self._df[term] = max(0, self._df[term] - 1)
        # Mark as deleted (empty tokens, empty text)
        self._chunks[idx] = InternalChunk(chunk_id=chunk_id, text="", source="", citation="")
        self._n = max(0, self._n - 1)
        return True

    def search(self, query: str, top_k: int = 10) -> list[tuple[InternalChunk, float]]:
        """Return top-k chunks with BM25 scores."""
        if not self._chunks or self._n == 0:
            return []

        query_tokens = _tokenise(query)
        if not query_tokens:
            return []

        scores: dict[int, float] = defaultdict(float)

        for term in query_tokens:
            df = self._df.get(term, 0)
            if df == 0:
                continue
            # IDF using Robertson-Spärck Jones formula
            idf = math.log((self._n - df + 0.5) / (df + 0.5) + 1)

            for idx, chunk in enumerate(self._chunks):
                if not chunk.text:  # deleted
                    continue
                tf = chunk.tokens.count(term)
                if tf == 0:
                    continue
                dl = len(chunk.tokens)
                denom = tf + BM25_K1 * (1 - BM25_B + BM25_B * dl / max(1, self._avgdl))
                scores[idx] += idf * (tf * (BM25_K1 + 1)) / denom

        if not scores:
            return []

        # Normalise to [0, 1] range
        max_score = max(scores.values()) if scores else 1.0
        if max_score <= 0:
            max_score = 1.0

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
        return [
            (self._chunks[idx], score / max_score)
            for idx, score in ranked
            if self._chunks[idx].text  # skip deleted
        ]

    def clear(self) -> None:
        """Clear all indexed chunks."""
        self._chunks.clear()
        self._chunk_map.clear()
        self._df.clear()
        self._avgdl = 0.0
        self._n = 0

    @property
    def size(self) -> int:
        return self._n


# ---------------------------------------------------------------------------
# MOCK Reranker (no model required)
# ---------------------------------------------------------------------------


def _mock_rerank(
    query: str,
    results: list[tuple[InternalChunk, float]],
    top_k: int,
) -> list[tuple[InternalChunk, float]]:
    """Rerank using keyword overlap between query and chunk text.

    Not as accurate as a real cross-encoder, but deterministic and offline.
    Uses Jaccard similarity between query tokens and chunk tokens.
    """
    query_tokens = set(_tokenise(query))
    if not query_tokens:
        return results[:top_k]

    rescored: list[tuple[InternalChunk, float]] = []
    for chunk, original_score in results:
        chunk_tokens = set(_tokenise(chunk.text))
        # Jaccard similarity
        intersection = len(query_tokens & chunk_tokens)
        union = len(query_tokens | chunk_tokens)
        jaccard = intersection / union if union > 0 else 0.0
        # Blend: 0.4 * original + 0.6 * jaccard
        new_score = 0.4 * original_score + 0.6 * jaccard
        rescored.append((chunk, min(1.0, new_score)))

    rescored.sort(key=lambda x: x[1], reverse=True)
    return rescored[:top_k]


def _cross_encoder_rerank(
    query: str,
    results: list[tuple[InternalChunk, float]],
    top_k: int,
    model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
) -> list[tuple[InternalChunk, float]]:
    """Rerank using a real cross-encoder (requires sentence-transformers)."""
    try:
        from sentence_transformers import CrossEncoder  # type: ignore
        model = CrossEncoder(model_name)
        pairs = [(query, chunk.text) for chunk, _ in results]
        scores = model.predict(pairs)
        rescored = [
            (results[i][0], float(scores[i]))
            for i in range(len(results))
        ]
        rescored.sort(key=lambda x: x[1], reverse=True)
        # Normalise scores
        if rescored:
            max_s = max(s for _, s in rescored)
            min_s = min(s for _, s in rescored)
            rng = max_s - min_s
            if rng > 0:
                rescored = [(c, (s - min_s) / rng) for c, s in rescored]
        return rescored[:top_k]
    except ImportError:
        logger.warning("sentence-transformers not installed, falling back to mock reranker")
        return _mock_rerank(query, results, top_k)


# ---------------------------------------------------------------------------
# RRF (Reciprocal Rank Fusion)
# ---------------------------------------------------------------------------


def reciprocal_rank_fusion(
    semantic_results: list[tuple[InternalChunk, float]],
    bm25_results: list[tuple[InternalChunk, float]],
    semantic_weight: float = 0.6,
    k: int = RRF_K,
) -> list[tuple[InternalChunk, float]]:
    """Fuse semantic and BM25 rankings using RRF.

    RRF score for chunk c = w_sem * sum(1/(k+r_sem)) + w_bm25 * sum(1/(k+r_bm25))
    where r is the 1-based rank of c in that result list.
    """
    bm25_weight = 1.0 - semantic_weight
    rrf_scores: dict[str, float] = defaultdict(float)
    chunk_lookup: dict[str, InternalChunk] = {}

    for rank, (chunk, _) in enumerate(semantic_results, start=1):
        rrf_scores[chunk.chunk_id] += semantic_weight * (1.0 / (k + rank))
        chunk_lookup[chunk.chunk_id] = chunk

    for rank, (chunk, _) in enumerate(bm25_results, start=1):
        rrf_scores[chunk.chunk_id] += bm25_weight * (1.0 / (k + rank))
        chunk_lookup[chunk.chunk_id] = chunk

    # Normalise to [0, 1]
    if rrf_scores:
        max_score = max(rrf_scores.values())
        if max_score > 0:
            rrf_scores = {k: v / max_score for k, v in rrf_scores.items()}

    ranked = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)
    return [(chunk_lookup[cid], score) for cid, score in ranked]


# ---------------------------------------------------------------------------
# Retrieval Engine (combines all strategies)
# ---------------------------------------------------------------------------


class RetrievalEngine:
    """Manages BM25 index and coordinates retrieval strategies.

    This class is the single point of contact for all retrieval operations.
    It is shared across the FastAPI application via dependency injection.

    Usage:
        engine = RetrievalEngine()
        engine.add_chunk(InternalChunk(...))

        # Semantic search (requires a ChromaDB VectorStore)
        results = engine.search_hybrid(query, vectorstore, top_k=5)
    """

    def __init__(self) -> None:
        self._bm25 = BM25Index()
        self._chunk_registry: dict[str, list[str]] = {}  # doc_id → [chunk_ids]
        self._doc_registry: dict[str, dict[str, Any]] = {}  # doc_id → doc_info

    def add_chunks(
        self,
        chunks: list[InternalChunk],
        doc_id: str,
        doc_info: dict[str, Any] | None = None,
    ) -> None:
        """Add chunks to the BM25 index and register them."""
        for chunk in chunks:
            self._bm25.add(chunk)

        # Register doc → chunk mapping
        self._chunk_registry[doc_id] = [c.chunk_id for c in chunks]
        if doc_info:
            self._doc_registry[doc_id] = doc_info

    def remove_document(self, doc_id: str) -> int:
        """Remove all chunks for a document from the BM25 index."""
        chunk_ids = self._chunk_registry.pop(doc_id, [])
        self._doc_registry.pop(doc_id, None)
        removed = 0
        for cid in chunk_ids:
            if self._bm25.remove(cid):
                removed += 1
        return removed

    def search_bm25(
        self,
        query: str,
        top_k: int = 10,
        source_filter: str | None = None,
    ) -> list[tuple[InternalChunk, float]]:
        """BM25 keyword search."""
        results = self._bm25.search(query, top_k=top_k * 3)  # over-fetch for filtering
        if source_filter:
            results = [(c, s) for c, s in results if source_filter in c.source]
        return results[:top_k]

    def search_hybrid(
        self,
        query: str,
        semantic_results: list[tuple[InternalChunk, float]],
        top_k: int = 5,
        semantic_weight: float = 0.6,
        rerank: bool = True,
        use_cross_encoder: bool = False,
        source_filter: str | None = None,
    ) -> list[tuple[InternalChunk, float]]:
        """Hybrid search: RRF fusion of semantic + BM25, then optional reranking."""
        bm25_results = self.search_bm25(query, top_k=top_k * 2, source_filter=source_filter)

        if not semantic_results and not bm25_results:
            return []

        if not semantic_results:
            fused = bm25_results[:top_k]
        elif not bm25_results:
            fused = semantic_results[:top_k]
        else:
            fused = reciprocal_rank_fusion(
                semantic_results,
                bm25_results,
                semantic_weight=semantic_weight,
            )[:top_k * 2]

        if rerank and fused:
            if use_cross_encoder:
                fused = _cross_encoder_rerank(query, fused, top_k)
            else:
                fused = _mock_rerank(query, fused, top_k)
        else:
            fused = fused[:top_k]

        return fused

    def get_registered_documents(self) -> list[dict[str, Any]]:
        """Return info about all registered documents."""
        return [
            {
                "doc_id": doc_id,
                "chunk_count": len(chunk_ids),
                **self._doc_registry.get(doc_id, {}),
            }
            for doc_id, chunk_ids in self._chunk_registry.items()
        ]

    def document_exists(self, doc_id: str) -> bool:
        return doc_id in self._chunk_registry

    @property
    def bm25_size(self) -> int:
        return self._bm25.size

    def clear(self) -> None:
        """Clear all indexes."""
        self._bm25.clear()
        self._chunk_registry.clear()
        self._doc_registry.clear()
