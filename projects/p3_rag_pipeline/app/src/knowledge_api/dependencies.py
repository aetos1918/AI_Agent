"""
FastAPI dependency injection for shared application state.

Why dependency injection?
  FastAPI's Depends() system is the idiomatic way to share objects across
  requests without global state. Each dependency is created once at startup
  (using lifespan) and injected into route handlers on demand.

  Benefits:
  - Testable: replace real dependencies with mocks in tests
  - Explicit: route signatures show exactly what they need
  - Lifecycle-safe: cleanup happens in lifespan, not at module level

Application state shared via AppState (single instance):
  - VectorStore (ChromaDB)
  - Embedder (MOCK or real)
  - RetrievalEngine (BM25 + hybrid coordinator)
  - MetricsTracker (request counters and latencies)
"""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path
from typing import Annotated

from fastapi import Depends, Request

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Add P2 doc_qa to path so we can reuse its embedder and vectorstore
# P3 is intentionally built on P2's retrieval primitives.
# In a real project these would be installed as packages.
# ---------------------------------------------------------------------------

_P2_SRC = (
    Path(__file__).resolve().parents[6]
    / "p2_semantic_search" / "app" / "src"
)
if _P2_SRC.exists() and str(_P2_SRC) not in sys.path:
    sys.path.insert(0, str(_P2_SRC))

# Try to import P2 components; fall back gracefully if not available
try:
    from doc_qa.embedder import Embedder  # type: ignore
    from doc_qa.models import EmbeddingProvider  # type: ignore
    from doc_qa.vectorstore import VectorStore  # type: ignore
    _P2_AVAILABLE = True
    logger.info("P2 doc_qa modules loaded successfully")
except ImportError:
    _P2_AVAILABLE = False
    logger.warning(
        "P2 doc_qa not available. Using inline mock implementations. "
        "Install from projects/p2_semantic_search/app to enable ChromaDB."
    )

from knowledge_api.retrieval import RetrievalEngine


# ---------------------------------------------------------------------------
# Fallback minimal implementations (when P2 is not installed)
# ---------------------------------------------------------------------------

if not _P2_AVAILABLE:
    import hashlib
    import math
    import re
    from collections import Counter

    _MOCK_DIM = 384

    def _mock_embed(text: str) -> list[float]:
        vec = [0.0] * _MOCK_DIM
        h = hashlib.md5(text.encode()).digest()
        for i in range(min(16, _MOCK_DIM)):
            vec[i] = (h[i] - 128) / 256.0
        tokens = re.findall(r"[a-z]+", text.lower())
        if tokens:
            counts = Counter(tokens)
            total = len(tokens)
            for word, freq in counts.items():
                tf = freq / total
                slot = int(hashlib.md5(word.encode()).hexdigest(), 16) % _MOCK_DIM
                vec[slot] += tf
        mag = math.sqrt(sum(x * x for x in vec))
        if mag > 1e-10:
            vec = [x / mag for x in vec]
        return vec

    class _MockEmbedder:
        def embed_query(self, text: str) -> list[float]:
            return _mock_embed(text)
        def embed_texts(self, texts: list[str]) -> list[list[float]]:
            return [_mock_embed(t) for t in texts]

    class _MockVectorStore:
        def __init__(self) -> None:
            self._chunks: list = []
            self._vectors: list = []

        def add_chunks(self, chunks: list, vectors: list, **kwargs) -> int:
            self._chunks.extend(chunks)
            self._vectors.extend(vectors)
            return len(chunks)

        def search(self, query_vec: list[float], top_k: int = 5, **kwargs):
            if not self._chunks:
                from knowledge_api.retrieval import InternalChunk
                diag = type("D", (), {"query": "", "total_chunks_in_index": 0,
                                      "max_score": 0.0, "mean_score": 0.0,
                                      "min_score": 0.0, "retrieval_time_ms": 0.0,
                                      "results_returned": 0, "top_k_requested": top_k})()
                return [], diag
            # Simple dot-product similarity
            scores = []
            for i, vec in enumerate(self._vectors):
                dot = sum(a * b for a, b in zip(query_vec, vec))
                scores.append((i, max(0.0, min(1.0, dot))))
            scores.sort(key=lambda x: x[1], reverse=True)
            top = scores[:top_k]
            from knowledge_api.retrieval import InternalChunk
            results = []
            for rank, (idx, score) in enumerate(top, 1):
                c = self._chunks[idx]
                # Wrap as a SearchResult-like object
                results.append(type("R", (), {
                    "chunk": c, "score": score, "rank": rank
                })())
            diag = type("D", (), {
                "query": "", "total_chunks_in_index": len(self._chunks),
                "max_score": top[0][1] if top else 0.0,
                "mean_score": sum(s for _, s in top) / len(top) if top else 0.0,
                "min_score": top[-1][1] if top else 0.0,
                "retrieval_time_ms": 1.0, "results_returned": len(results),
                "top_k_requested": top_k,
            })()
            return results, diag

        def delete_document(self, doc_id: str) -> int:
            return 0

        def document_exists(self, doc_id: str) -> bool:
            return False

        def count(self) -> int:
            return len(self._chunks)

        def list_sources(self) -> list[str]:
            return []

    Embedder = _MockEmbedder  # type: ignore
    VectorStore = _MockVectorStore  # type: ignore

    class _MockEmbeddingProvider:
        MOCK = "mock"

    EmbeddingProvider = _MockEmbeddingProvider  # type: ignore


# ---------------------------------------------------------------------------
# Metrics tracker
# ---------------------------------------------------------------------------


class MetricsTracker:
    """In-memory request metrics tracker."""

    def __init__(self) -> None:
        self._start_time = time.monotonic()
        self._total_requests: int = 0
        self._endpoint_counts: dict[str, int] = {}
        self._total_latency_ms: float = 0.0
        self._doc_count: int = 0

    def record_request(self, endpoint: str, latency_ms: float) -> None:
        self._total_requests += 1
        self._endpoint_counts[endpoint] = self._endpoint_counts.get(endpoint, 0) + 1
        self._total_latency_ms += latency_ms

    def increment_docs(self) -> None:
        self._doc_count += 1

    def decrement_docs(self) -> None:
        self._doc_count = max(0, self._doc_count - 1)

    @property
    def uptime_seconds(self) -> float:
        return time.monotonic() - self._start_time

    @property
    def total_requests(self) -> int:
        return self._total_requests

    @property
    def endpoint_counts(self) -> dict[str, int]:
        return dict(self._endpoint_counts)

    @property
    def avg_latency_ms(self) -> float:
        if self._total_requests == 0:
            return 0.0
        return self._total_latency_ms / self._total_requests

    @property
    def doc_count(self) -> int:
        return self._doc_count


# ---------------------------------------------------------------------------
# Application state (single instance, created at lifespan startup)
# ---------------------------------------------------------------------------


class AppState:
    """Holds all shared application state.

    Created once at application startup via the lifespan context manager.
    Injected into route handlers via FastAPI's dependency injection.
    """

    def __init__(self, persist_dir: str = ".chroma_db_p3") -> None:
        logger.info("Initialising AppState (persist_dir=%s)", persist_dir)

        # Embedding provider
        if _P2_AVAILABLE:
            self.embedder = Embedder(provider=EmbeddingProvider.MOCK)
        else:
            self.embedder = Embedder()  # type: ignore

        # Vector store
        if _P2_AVAILABLE:
            self.vector_store = VectorStore(
                persist_dir=persist_dir,
                collection_name="knowledge_base",
            )
        else:
            self.vector_store = VectorStore()  # type: ignore

        # Retrieval engine (BM25 + hybrid)
        self.retrieval_engine = RetrievalEngine()

        # Metrics
        self.metrics = MetricsTracker()

        logger.info("AppState initialised")

    def shutdown(self) -> None:
        """Cleanup resources on shutdown."""
        logger.info("AppState shutdown")


# ---------------------------------------------------------------------------
# FastAPI dependency functions
# ---------------------------------------------------------------------------


def get_app_state(request: Request) -> AppState:
    """Dependency: returns the shared AppState from the request's app state."""
    return request.app.state.app_state


def get_embedder(state: Annotated[AppState, Depends(get_app_state)]) -> "Embedder":
    return state.embedder


def get_vector_store(state: Annotated[AppState, Depends(get_app_state)]) -> "VectorStore":
    return state.vector_store


def get_retrieval_engine(
    state: Annotated[AppState, Depends(get_app_state)]
) -> RetrievalEngine:
    return state.retrieval_engine


def get_metrics(
    state: Annotated[AppState, Depends(get_app_state)]
) -> MetricsTracker:
    return state.metrics
