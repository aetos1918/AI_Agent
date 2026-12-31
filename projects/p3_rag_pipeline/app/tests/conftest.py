"""
Shared pytest fixtures for the Knowledge Base API tests.

All tests use an in-process FastAPI TestClient — no real HTTP, no ports.
The AppState is replaced with a mock-based state so tests are:
  - Offline (no API keys)
  - Fast (no real ChromaDB, no disk I/O)
  - Isolated (each test gets its own state via function-scoped fixtures)

Fixture hierarchy:
  mock_state  → AppState with MOCK embedder + in-memory vector store
  client      → TestClient with mock_state injected
  ingested_client → client with sample content already ingested
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Add the src directory to path
_SRC = Path(__file__).parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from fastapi.testclient import TestClient

from knowledge_api.app import app
from knowledge_api.dependencies import AppState, get_app_state
from knowledge_api.retrieval import RetrievalEngine

SAMPLE_CONTENT = """
Retrieval-Augmented Generation (RAG) is an AI framework that combines a
retrieval system with a language model to answer questions from documents.

BM25 is a ranking function used in information retrieval. It computes a
relevance score based on term frequency and inverse document frequency.

Hybrid search combines dense vector retrieval with sparse BM25 retrieval
using Reciprocal Rank Fusion (RRF) to merge the ranked result lists.

FastAPI is a modern Python web framework for building APIs. It uses Pydantic
for request validation and generates OpenAPI documentation automatically.

Server-Sent Events (SSE) allow a server to push data to a client over HTTP.
Unlike WebSockets, SSE is unidirectional and uses standard HTTP connections.
"""


@pytest.fixture()
def mock_state() -> AppState:
    """Return an AppState using all-mock providers (no network, no disk)."""
    state = AppState.__new__(AppState)

    # Mock embedder (inline, no P2 dependency)
    import hashlib
    import math
    import re
    from collections import Counter

    class MockEmbedder:
        def embed_query(self, text: str) -> list[float]:
            return self._embed(text)
        def embed_texts(self, texts: list[str]) -> list[list[float]]:
            return [self._embed(t) for t in texts]
        def _embed(self, text: str) -> list[float]:
            vec = [0.0] * 384
            h = hashlib.md5(text.encode()).digest()
            for i in range(16):
                vec[i] = (h[i] - 128) / 256.0
            tokens = re.findall(r"[a-z]+", text.lower())
            if tokens:
                counts = Counter(tokens)
                total = len(tokens)
                for word, freq in counts.items():
                    tf = freq / total
                    slot = int(hashlib.md5(word.encode()).hexdigest(), 16) % 384
                    vec[slot] += tf
            mag = math.sqrt(sum(x * x for x in vec))
            if mag > 1e-10:
                vec = [x / mag for x in vec]
            return vec

    class MockVectorStore:
        def __init__(self):
            self._chunks = []
            self._vectors = []
        def add_chunks(self, chunks, vectors, **kwargs):
            self._chunks.extend(chunks)
            self._vectors.extend(vectors)
            return len(chunks)
        def search(self, query_vec, top_k=5, **kwargs):
            if not self._chunks:
                diag = type("D", (), {
                    "query": "", "total_chunks_in_index": 0,
                    "max_score": 0.0, "mean_score": 0.0, "min_score": 0.0,
                    "retrieval_time_ms": 0.0, "results_returned": 0, "top_k_requested": top_k
                })()
                return [], diag
            scores = []
            for i, vec in enumerate(self._vectors):
                dot = sum(a * b for a, b in zip(query_vec, vec))
                scores.append((i, max(0.0, min(1.0, dot))))
            scores.sort(key=lambda x: x[1], reverse=True)
            top = scores[:top_k]
            results = []
            for rank, (idx, score) in enumerate(top, 1):
                c = self._chunks[idx]
                results.append(type("R", (), {"chunk": c, "score": score, "rank": rank})())
            diag = type("D", (), {
                "query": "", "total_chunks_in_index": len(self._chunks),
                "max_score": top[0][1] if top else 0.0,
                "mean_score": sum(s for _, s in top) / len(top) if top else 0.0,
                "min_score": top[-1][1] if top else 0.0,
                "retrieval_time_ms": 1.0, "results_returned": len(results),
                "top_k_requested": top_k
            })()
            return results, diag
        def delete_document(self, doc_id):
            return 0
        def document_exists(self, doc_id):
            return False
        def count(self):
            return len(self._chunks)
        def list_sources(self):
            return []

    from knowledge_api.dependencies import MetricsTracker

    state.embedder = MockEmbedder()
    state.vector_store = MockVectorStore()
    state.retrieval_engine = RetrievalEngine()
    state.metrics = MetricsTracker()
    return state


@pytest.fixture()
def client(mock_state: AppState) -> TestClient:
    """TestClient with mock state dependency override."""
    app.dependency_overrides[get_app_state] = lambda: mock_state
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def ingested_client(client: TestClient) -> TestClient:
    """TestClient with SAMPLE_CONTENT already ingested."""
    response = client.post(
        "/api/v1/documents/ingest",
        json={
            "content": SAMPLE_CONTENT.strip(),
            "title": "Test Knowledge Base",
            "source": "test_kb.txt",
            "chunk_size": 200,
            "chunk_overlap": 20,
        },
    )
    assert response.status_code == 201, f"Ingestion failed: {response.text}"
    return client
