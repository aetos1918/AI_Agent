"""
Tests for the Production AI Engineering Platform.

All tests are offline — no API keys, no network, no real ChromaDB.
Uses FastAPI TestClient + dependency override for PlatformState.

Test classes:
  TestHealth       - /health endpoint
  TestMetrics      - /metrics endpoint  
  TestIngestion    - Document ingestion
  TestSearch       - Search modes
  TestAsk          - RAG Q&A
  TestStream       - SSE streaming
  TestEvaluation   - RAGAS-proxy evaluation
  TestSecurity     - API key auth
  TestRAGPipeline  - Unit tests for RAG components
  TestEvalMetrics  - Unit tests for evaluation metrics
  TestConfig       - Settings validation
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_SRC = Path(__file__).parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from fastapi.testclient import TestClient

from platform.api import PlatformState, app, get_platform
from platform.config import Settings, get_settings
from platform.evaluation import (
    RAGEvaluator,
    compute_answer_relevance,
    compute_context_precision,
    compute_context_recall,
    compute_faithfulness,
)
from platform.models import EvalSample
from platform.observability import MetricsCollector
from platform.rag import BM25Index, Chunk, MockEmbedder, RAGPipeline, chunk_text
from platform.security import RateLimiter

SAMPLE_CONTENT = (
    "RAG (Retrieval-Augmented Generation) is an AI framework that combines "
    "document retrieval with language model generation. It retrieves relevant "
    "passages from a knowledge base and uses them as context for generating answers. "
    "BM25 is a ranking function used in information retrieval based on term frequency. "
    "Hybrid search combines dense vector similarity with sparse BM25 keyword matching."
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def mock_settings() -> Settings:
    get_settings.cache_clear()
    s = Settings(
        auth_enabled=True,
        api_keys="test-key-123",
        rate_limit_enabled=False,
    )
    get_settings.cache_clear()
    return s


@pytest.fixture()
def mock_platform(mock_settings: Settings) -> PlatformState:
    return PlatformState(settings=mock_settings)


@pytest.fixture()
def client(mock_platform: PlatformState) -> TestClient:
    app.dependency_overrides[get_platform] = lambda: mock_platform
    app.dependency_overrides[get_settings] = lambda: mock_platform.settings
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers() -> dict[str, str]:
    return {"X-API-Key": "test-key-123"}


@pytest.fixture()
def ingested_client(client: TestClient, auth_headers: dict) -> TestClient:
    resp = client.post(
        "/api/v1/documents/ingest",
        json={"content": SAMPLE_CONTENT, "source": "test.txt", "chunk_size": 150},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    return client


# ---------------------------------------------------------------------------
# TestHealth
# ---------------------------------------------------------------------------


class TestHealth:
    def test_health_returns_200(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_health_status_healthy(self, client):
        data = client.get("/health").json()
        assert data["status"] == "healthy"

    def test_health_has_components(self, client):
        data = client.get("/health").json()
        assert len(data["components"]) >= 2

    def test_health_has_version(self, client):
        data = client.get("/health").json()
        assert data["version"] == "1.0.0"

    def test_health_no_auth_required(self, client):
        # Health is public
        resp = client.get("/health")
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# TestMetrics
# ---------------------------------------------------------------------------


class TestMetrics:
    def test_metrics_returns_200(self, client):
        resp = client.get("/metrics")
        assert resp.status_code == 200

    def test_metrics_has_uptime(self, client):
        data = client.get("/metrics").json()
        assert data["uptime_seconds"] >= 0


# ---------------------------------------------------------------------------
# TestIngestion
# ---------------------------------------------------------------------------


class TestIngestion:
    def test_ingest_returns_201(self, client, auth_headers):
        resp = client.post(
            "/api/v1/documents/ingest",
            json={"content": "RAG is retrieval augmented generation for AI systems.", "source": "doc.txt"},
            headers=auth_headers,
        )
        assert resp.status_code == 201

    def test_ingest_has_doc_id(self, client, auth_headers):
        resp = client.post(
            "/api/v1/documents/ingest",
            json={"content": "BM25 is a keyword ranking function used in search engines.", "source": "bm25.txt"},
            headers=auth_headers,
        )
        data = resp.json()
        assert "doc_id" in data
        assert len(data["doc_id"]) == 12

    def test_ingest_duplicate_returns_already_indexed(self, client, auth_headers):
        body = {"content": "FastAPI is a Python web framework with automatic validation.", "source": "fastapi.txt"}
        client.post("/api/v1/documents/ingest", json=body, headers=auth_headers)
        resp = client.post("/api/v1/documents/ingest", json=body, headers=auth_headers)
        assert resp.json()["already_indexed"] is True

    def test_ingest_short_content_returns_422(self, client, auth_headers):
        resp = client.post(
            "/api/v1/documents/ingest",
            json={"content": "short", "source": "s.txt"},
            headers=auth_headers,
        )
        assert resp.status_code == 422

    def test_ingest_requires_auth(self, client):
        resp = client.post(
            "/api/v1/documents/ingest",
            json={"content": "valid content here for the api.", "source": "s.txt"},
        )
        assert resp.status_code == 401

    def test_list_documents_after_ingest(self, ingested_client, auth_headers):
        data = ingested_client.get("/api/v1/documents", headers=auth_headers).json()
        assert data["total"] >= 1

    def test_delete_document(self, ingested_client, auth_headers):
        docs = ingested_client.get("/api/v1/documents", headers=auth_headers).json()
        doc_id = docs["documents"][0]["doc_id"]
        resp = ingested_client.delete(f"/api/v1/documents/{doc_id}", headers=auth_headers)
        assert resp.status_code == 200
        assert resp.json()["success"] is True

    def test_delete_nonexistent_returns_404(self, client, auth_headers):
        resp = client.delete("/api/v1/documents/nonexistent", headers=auth_headers)
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# TestSearch
# ---------------------------------------------------------------------------


class TestSearch:
    def test_search_hybrid_returns_200(self, ingested_client, auth_headers):
        resp = ingested_client.post(
            "/api/v1/search",
            json={"query": "RAG retrieval", "mode": "hybrid"},
            headers=auth_headers,
        )
        assert resp.status_code == 200

    def test_search_returns_results(self, ingested_client, auth_headers):
        data = ingested_client.post(
            "/api/v1/search",
            json={"query": "RAG retrieval", "mode": "bm25"},
            headers=auth_headers,
        ).json()
        assert data["total_results"] > 0

    def test_search_scores_valid_range(self, ingested_client, auth_headers):
        data = ingested_client.post(
            "/api/v1/search",
            json={"query": "BM25 keyword", "mode": "bm25"},
            headers=auth_headers,
        ).json()
        for hit in data["results"]:
            assert 0.0 <= hit["score"] <= 1.0

    def test_search_empty_index_returns_empty(self, client, auth_headers):
        data = client.post(
            "/api/v1/search",
            json={"query": "test query"},
            headers=auth_headers,
        ).json()
        assert data["total_results"] == 0

    def test_search_empty_query_returns_422(self, client, auth_headers):
        resp = client.post(
            "/api/v1/search",
            json={"query": ""},
            headers=auth_headers,
        )
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# TestAsk
# ---------------------------------------------------------------------------


class TestAsk:
    def test_ask_returns_200(self, ingested_client, auth_headers):
        resp = ingested_client.post(
            "/api/v1/ask",
            json={"question": "What is RAG?"},
            headers=auth_headers,
        )
        assert resp.status_code == 200

    def test_ask_has_answer(self, ingested_client, auth_headers):
        data = ingested_client.post(
            "/api/v1/ask",
            json={"question": "What is RAG?"},
            headers=auth_headers,
        ).json()
        assert "answer" in data
        assert len(data["answer"]) > 10

    def test_ask_confidence_valid(self, ingested_client, auth_headers):
        data = ingested_client.post(
            "/api/v1/ask",
            json={"question": "What is BM25?"},
            headers=auth_headers,
        ).json()
        assert 0.0 <= data["confidence"] <= 1.0

    def test_ask_empty_index_not_found(self, client, auth_headers):
        data = client.post(
            "/api/v1/ask",
            json={"question": "What is RAG?"},
            headers=auth_headers,
        ).json()
        assert data["answer_found"] is False

    def test_ask_with_sources(self, ingested_client, auth_headers):
        data = ingested_client.post(
            "/api/v1/ask",
            json={"question": "What is RAG?", "return_sources": True},
            headers=auth_headers,
        ).json()
        assert isinstance(data["sources"], list)


# ---------------------------------------------------------------------------
# TestStream
# ---------------------------------------------------------------------------


class TestStream:
    def test_stream_returns_200(self, ingested_client, auth_headers):
        resp = ingested_client.post(
            "/api/v1/ask/stream",
            json={"question": "What is RAG?"},
            headers=auth_headers,
        )
        assert resp.status_code == 200

    def test_stream_content_type_sse(self, ingested_client, auth_headers):
        resp = ingested_client.post(
            "/api/v1/ask/stream",
            json={"question": "What is RAG?"},
            headers=auth_headers,
        )
        assert "text/event-stream" in resp.headers.get("content-type", "")

    def test_stream_has_done_event(self, ingested_client, auth_headers):
        resp = ingested_client.post(
            "/api/v1/ask/stream",
            json={"question": "What is RAG?"},
            headers=auth_headers,
        )
        assert "event: done" in resp.text


# ---------------------------------------------------------------------------
# TestEvaluation
# ---------------------------------------------------------------------------


class TestEvaluation:
    def test_evaluate_returns_200(self, client, auth_headers):
        resp = client.post(
            "/api/v1/evaluate",
            json={"samples": [{
                "question": "What is RAG?",
                "generated_answer": "RAG combines retrieval with generation.",
                "ground_truth": "RAG is Retrieval-Augmented Generation.",
                "retrieved_contexts": ["RAG is retrieval augmented generation for AI."],
            }]},
            headers=auth_headers,
        )
        assert resp.status_code == 200

    def test_evaluate_metrics_in_range(self, client, auth_headers):
        data = client.post(
            "/api/v1/evaluate",
            json={"samples": [{
                "question": "What is RAG?",
                "generated_answer": "RAG combines retrieval with generation systems.",
                "ground_truth": "RAG uses retrieval for generation.",
                "retrieved_contexts": ["RAG retrieval generation AI system"],
            }]},
            headers=auth_headers,
        ).json()
        m = data["metrics"]
        for key in ["faithfulness", "answer_relevance", "context_recall", "context_precision"]:
            assert 0.0 <= m[key] <= 1.0


# ---------------------------------------------------------------------------
# TestSecurity
# ---------------------------------------------------------------------------


class TestSecurity:
    def test_missing_key_returns_401(self, client):
        resp = client.post(
            "/api/v1/documents/ingest",
            json={"content": "valid content here for the test.", "source": "s.txt"},
        )
        assert resp.status_code == 401

    def test_invalid_key_returns_401(self, client):
        resp = client.post(
            "/api/v1/documents/ingest",
            json={"content": "valid content here for the test.", "source": "s.txt"},
            headers={"X-API-Key": "invalid-key"},
        )
        assert resp.status_code == 401

    def test_valid_key_succeeds(self, client, auth_headers):
        resp = client.get("/api/v1/documents", headers=auth_headers)
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# TestRAGPipeline (unit tests)
# ---------------------------------------------------------------------------


class TestRAGPipeline:
    def test_chunk_text_produces_chunks(self):
        text = "paragraph one. " * 50
        chunks = chunk_text(text, chunk_size=100, chunk_overlap=10)
        assert len(chunks) > 1

    def test_mock_embedder_produces_vector(self):
        emb = MockEmbedder()
        vec = emb.embed("hello world")
        assert len(vec) == MockEmbedder.DIM
        assert all(isinstance(v, float) for v in vec)

    def test_mock_embedder_deterministic(self):
        emb = MockEmbedder()
        v1 = emb.embed("test text")
        v2 = emb.embed("test text")
        assert v1 == v2

    def test_bm25_search_ranks_correctly(self):
        idx = BM25Index()
        c1 = Chunk("c1", "RAG retrieval augmented generation", "s", "s")
        c2 = Chunk("c2", "Python cooking recipe baking", "s", "s")
        idx.add(c1)
        idx.add(c2)
        results = idx.search("RAG generation", top_k=2)
        assert results[0][0].chunk_id == "c1"

    def test_rag_pipeline_ingest_and_ask(self):
        pipeline = RAGPipeline()
        pipeline.ingest(
            content=SAMPLE_CONTENT,
            title="Test", source="test.txt",
            metadata={}, chunk_size=150,
        )
        result = pipeline.ask("What is RAG?")
        assert result["answer"]
        assert 0.0 <= result["confidence"] <= 1.0


# ---------------------------------------------------------------------------
# TestEvalMetrics (unit tests)
# ---------------------------------------------------------------------------


class TestEvalMetrics:
    def test_faithfulness_high_when_answer_in_context(self):
        answer = "RAG combines retrieval with generation"
        context = ["RAG is retrieval augmented generation combining retrieval with generation systems"]
        score = compute_faithfulness(answer, context)
        assert score > 0.5

    def test_faithfulness_zero_on_empty(self):
        assert compute_faithfulness("", []) == 0.0

    def test_answer_relevance_high_when_question_answered(self):
        question = "What is RAG?"
        answer = "RAG is retrieval augmented generation"
        score = compute_answer_relevance(answer, question)
        assert score > 0.0

    def test_context_recall_high_when_gt_covered(self):
        contexts = ["RAG is retrieval augmented generation used for QA"]
        gt = "RAG is retrieval augmented generation"
        score = compute_context_recall(contexts, gt)
        assert score > 0.5

    def test_context_precision_positive(self):
        contexts = ["RAG retrieval generation", "cooking pasta recipe"]
        question = "What is RAG?"
        score = compute_context_precision(contexts, question)
        assert score > 0.0

    def test_evaluator_batch_full_pipeline(self):
        evaluator = RAGEvaluator()
        samples = [
            EvalSample(
                question="What is RAG?",
                generated_answer="RAG is retrieval augmented generation",
                ground_truth="RAG combines retrieval with generation",
                retrieved_contexts=["RAG retrieval augmented generation system"],
            ),
        ]
        result = evaluator.evaluate_batch(samples)
        assert result["sample_count"] == 1
        assert 0.0 <= result["metrics"].overall_score <= 1.0


# ---------------------------------------------------------------------------
# TestConfig
# ---------------------------------------------------------------------------


class TestConfig:
    def test_default_settings_work_offline(self):
        get_settings.cache_clear()
        s = Settings()
        assert s.is_offline is True
        get_settings.cache_clear()

    def test_api_key_set_parsed(self):
        s = Settings(api_keys="key1,key2,key3")
        assert "key1" in s.api_key_set
        assert len(s.api_key_set) == 3

    def test_rate_limiter_allows_first_request(self):
        limiter = RateLimiter(requests_per_minute=10)
        assert limiter.check("127.0.0.1") is True

    def test_metrics_collector_records(self):
        m = MetricsCollector()
        m.record_request("/test", 50.0)
        snap = m.snapshot()
        assert snap["total_requests"] == 1
        assert snap["avg_response_time_ms"] == 50.0
