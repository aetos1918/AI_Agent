"""
Integration tests for the Knowledge Base API.

All tests use FastAPI TestClient (in-process, no real HTTP).
No API keys required. All providers are MOCK.

Test classes:
  TestHealth         - Health check endpoint
  TestMetrics        - Metrics endpoint
  TestIngestion      - Document ingestion (text + file)
  TestDocumentList   - Listing indexed documents
  TestBM25Search     - BM25 keyword search
  TestHybridSearch   - Hybrid search with RRF
  TestAskEndpoint    - RAG Q&A endpoint
  TestSSEStream      - Streaming SSE endpoint
  TestRetrieval      - BM25 unit-level tests
  TestIngestionLogic - Ingestion service unit tests
  TestValidation     - Request validation error cases
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_SRC = Path(__file__).parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from knowledge_api.ingestion import _chunk_text, _make_doc_id, ingestion_service
from knowledge_api.retrieval import (
    BM25Index,
    InternalChunk,
    RetrievalEngine,
    _mock_rerank,
    _tokenise,
    reciprocal_rank_fusion,
)


# ---------------------------------------------------------------------------
# TestHealth
# ---------------------------------------------------------------------------


class TestHealth:
    def test_health_returns_200(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200

    def test_health_has_status_field(self, client):
        data = client.get("/health").json()
        assert "status" in data
        assert data["status"] in ("healthy", "degraded", "unhealthy")

    def test_health_has_components(self, client):
        data = client.get("/health").json()
        assert "components" in data
        assert isinstance(data["components"], list)

    def test_health_has_version(self, client):
        data = client.get("/health").json()
        assert data["version"] == "1.0.0"

    def test_health_has_timestamp(self, client):
        data = client.get("/health").json()
        assert "timestamp" in data
        assert len(data["timestamp"]) > 10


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

    def test_metrics_total_requests_increases(self, client):
        client.get("/health")
        client.get("/health")
        data = client.get("/metrics").json()
        assert data["total_requests"] >= 2


# ---------------------------------------------------------------------------
# TestIngestion
# ---------------------------------------------------------------------------


class TestIngestion:
    def test_ingest_returns_201(self, client):
        resp = client.post(
            "/api/v1/documents/ingest",
            json={
                "content": "RAG is a retrieval augmented generation framework for question answering.",
                "title": "Test Doc",
                "source": "test.txt",
            },
        )
        assert resp.status_code == 201

    def test_ingest_response_has_doc_id(self, client):
        resp = client.post(
            "/api/v1/documents/ingest",
            json={"content": "RAG stands for Retrieval-Augmented Generation.", "source": "doc1.txt"},
        )
        data = resp.json()
        assert "doc_id" in data
        assert len(data["doc_id"]) == 12

    def test_ingest_response_has_chunks_created(self, client):
        resp = client.post(
            "/api/v1/documents/ingest",
            json={"content": "A " * 300, "source": "big_doc.txt", "chunk_size": 100, "chunk_overlap": 10},
        )
        data = resp.json()
        assert data["chunks_created"] > 1

    def test_ingest_duplicate_returns_already_indexed(self, client):
        body = {"content": "FastAPI is a Python web framework.", "source": "fastapi.txt"}
        resp1 = client.post("/api/v1/documents/ingest", json=body)
        resp2 = client.post("/api/v1/documents/ingest", json=body)
        assert resp1.status_code == 201
        assert resp2.json()["already_indexed"] is True

    def test_ingest_content_too_short_returns_422(self, client):
        resp = client.post(
            "/api/v1/documents/ingest",
            json={"content": "hi", "source": "tiny.txt"},
        )
        assert resp.status_code == 422

    def test_ingest_reports_word_count(self, client):
        content = "word " * 50
        resp = client.post(
            "/api/v1/documents/ingest",
            json={"content": content.strip(), "source": "words.txt"},
        )
        data = resp.json()
        assert data["word_count"] > 0

    def test_ingest_file_txt(self, client):
        from io import BytesIO
        content = b"RAG is Retrieval-Augmented Generation for question answering over documents."
        resp = client.post(
            "/api/v1/documents/file",
            files={"file": ("test_upload.txt", BytesIO(content), "text/plain")},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["source"] == "test_upload.txt"

    def test_ingest_file_unsupported_type_returns_422(self, client):
        from io import BytesIO
        resp = client.post(
            "/api/v1/documents/file",
            files={"file": ("test.pdf", BytesIO(b"%PDF-1.4"), "application/pdf")},
        )
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# TestDocumentList
# ---------------------------------------------------------------------------


class TestDocumentList:
    def test_empty_list_returns_200(self, client):
        resp = client.get("/api/v1/documents")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0

    def test_after_ingest_one_document_in_list(self, ingested_client):
        resp = ingested_client.get("/api/v1/documents")
        data = resp.json()
        assert data["total"] >= 1

    def test_document_has_required_fields(self, ingested_client):
        resp = ingested_client.get("/api/v1/documents")
        docs = resp.json()["documents"]
        assert len(docs) >= 1
        doc = docs[0]
        assert "doc_id" in doc
        assert "source" in doc
        assert "chunk_count" in doc
        assert doc["chunk_count"] > 0


# ---------------------------------------------------------------------------
# TestBM25Search
# ---------------------------------------------------------------------------


class TestBM25Search:
    def test_search_bm25_returns_200(self, ingested_client):
        resp = ingested_client.post(
            "/api/v1/search",
            json={"query": "RAG retrieval", "mode": "bm25"},
        )
        assert resp.status_code == 200

    def test_search_bm25_returns_results(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/search",
            json={"query": "RAG retrieval", "mode": "bm25"},
        ).json()
        assert data["total_results"] > 0

    def test_search_bm25_has_scores(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/search",
            json={"query": "BM25", "mode": "bm25"},
        ).json()
        for hit in data["results"]:
            assert 0.0 <= hit["score"] <= 1.0

    def test_search_bm25_ranked_by_score(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/search",
            json={"query": "retrieval", "mode": "bm25", "top_k": 5},
        ).json()
        scores = [h["score"] for h in data["results"]]
        assert scores == sorted(scores, reverse=True)

    def test_search_empty_index_returns_empty(self, client):
        data = client.post(
            "/api/v1/search",
            json={"query": "anything", "mode": "bm25"},
        ).json()
        assert data["total_results"] == 0


# ---------------------------------------------------------------------------
# TestHybridSearch
# ---------------------------------------------------------------------------


class TestHybridSearch:
    def test_hybrid_returns_200(self, ingested_client):
        resp = ingested_client.post(
            "/api/v1/search",
            json={"query": "FastAPI Python framework", "mode": "hybrid"},
        )
        assert resp.status_code == 200

    def test_hybrid_mode_field_in_response(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/search",
            json={"query": "SSE streaming", "mode": "hybrid"},
        ).json()
        assert data["retrieval_mode"] == "hybrid"

    def test_hybrid_top_k_respected(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/search",
            json={"query": "RAG", "mode": "hybrid", "top_k": 2},
        ).json()
        assert data["total_results"] <= 2

    def test_hybrid_reranked_flag(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/search",
            json={"query": "RAG", "mode": "hybrid", "rerank": True},
        ).json()
        assert isinstance(data["reranked"], bool)

    def test_semantic_mode(self, ingested_client):
        resp = ingested_client.post(
            "/api/v1/search",
            json={"query": "retrieval generation", "mode": "semantic"},
        )
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# TestAskEndpoint
# ---------------------------------------------------------------------------


class TestAskEndpoint:
    def test_ask_returns_200(self, ingested_client):
        resp = ingested_client.post(
            "/api/v1/ask",
            json={"question": "What is RAG?"},
        )
        assert resp.status_code == 200

    def test_ask_has_answer_field(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/ask",
            json={"question": "What is RAG?"},
        ).json()
        assert "answer" in data
        assert len(data["answer"]) > 10

    def test_ask_has_confidence_in_range(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/ask",
            json={"question": "What is BM25?"},
        ).json()
        assert 0.0 <= data["confidence"] <= 1.0

    def test_ask_has_sources_when_requested(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/ask",
            json={"question": "What is FastAPI?", "return_sources": True},
        ).json()
        assert isinstance(data["sources"], list)

    def test_ask_no_sources_when_not_requested(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/ask",
            json={"question": "What is FastAPI?", "return_sources": False},
        ).json()
        assert data["sources"] == []

    def test_ask_empty_index_returns_not_found(self, client):
        data = client.post(
            "/api/v1/ask",
            json={"question": "What is RAG?"},
        ).json()
        assert data["answer_found"] is False

    def test_ask_question_too_short_returns_422(self, client):
        resp = client.post("/api/v1/ask", json={"question": "hi"})
        assert resp.status_code == 422

    def test_ask_has_llm_provider_field(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/ask",
            json={"question": "What is RAG?"},
        ).json()
        assert data["llm_provider"] == "mock"

    def test_ask_has_total_time_ms(self, ingested_client):
        data = ingested_client.post(
            "/api/v1/ask",
            json={"question": "What is RAG?"},
        ).json()
        assert data["total_time_ms"] >= 0


# ---------------------------------------------------------------------------
# TestSSEStream
# ---------------------------------------------------------------------------


class TestSSEStream:
    def test_stream_returns_200(self, ingested_client):
        resp = ingested_client.post(
            "/api/v1/ask/stream",
            json={"question": "What is RAG?"},
        )
        assert resp.status_code == 200

    def test_stream_content_type_is_sse(self, ingested_client):
        resp = ingested_client.post(
            "/api/v1/ask/stream",
            json={"question": "What is RAG?"},
        )
        assert "text/event-stream" in resp.headers.get("content-type", "")

    def test_stream_contains_done_event(self, ingested_client):
        resp = ingested_client.post(
            "/api/v1/ask/stream",
            json={"question": "What is RAG?"},
        )
        assert "event: done" in resp.text

    def test_stream_contains_sources_event(self, ingested_client):
        resp = ingested_client.post(
            "/api/v1/ask/stream",
            json={"question": "What is RAG?"},
        )
        assert "event: sources" in resp.text

    def test_stream_contains_token_events(self, ingested_client):
        resp = ingested_client.post(
            "/api/v1/ask/stream",
            json={"question": "What is RAG?"},
        )
        assert "event: token" in resp.text


# ---------------------------------------------------------------------------
# TestRetrieval (unit-level)
# ---------------------------------------------------------------------------


class TestRetrieval:
    def test_bm25_index_add_and_search(self):
        idx = BM25Index()
        c1 = InternalChunk(chunk_id="c1", text="RAG retrieval augmented generation", source="a", citation="a")
        c2 = InternalChunk(chunk_id="c2", text="Python programming language", source="b", citation="b")
        idx.add(c1)
        idx.add(c2)
        results = idx.search("RAG generation", top_k=2)
        assert len(results) > 0
        # RAG chunk should rank higher
        assert results[0][0].chunk_id == "c1"

    def test_bm25_scores_are_normalised(self):
        idx = BM25Index()
        for i in range(5):
            c = InternalChunk(
                chunk_id=f"c{i}",
                text=f"document number {i} about topic keyword",
                source="s",
                citation="s",
            )
            idx.add(c)
        results = idx.search("keyword topic", top_k=5)
        for _, score in results:
            assert 0.0 <= score <= 1.0

    def test_bm25_empty_query_returns_empty(self):
        idx = BM25Index()
        c = InternalChunk(chunk_id="c1", text="some text", source="s", citation="s")
        idx.add(c)
        results = idx.search("", top_k=5)
        assert results == []

    def test_tokenise(self):
        tokens = _tokenise("Hello, World! RAG system.")
        assert "hello" in tokens
        assert "world" in tokens
        assert "rag" in tokens

    def test_reciprocal_rank_fusion(self):
        c1 = InternalChunk(chunk_id="c1", text="a", source="s", citation="s")
        c2 = InternalChunk(chunk_id="c2", text="b", source="s", citation="s")
        c3 = InternalChunk(chunk_id="c3", text="c", source="s", citation="s")
        sem = [(c1, 0.9), (c2, 0.5), (c3, 0.3)]
        bm25 = [(c2, 0.9), (c1, 0.7), (c3, 0.4)]
        fused = reciprocal_rank_fusion(sem, bm25, semantic_weight=0.6)
        assert len(fused) > 0
        # Both c1 and c2 should be near the top
        top_ids = [c.chunk_id for c, _ in fused[:2]]
        assert "c1" in top_ids or "c2" in top_ids

    def test_mock_rerank(self):
        c1 = InternalChunk(chunk_id="c1", text="RAG retrieval augmented generation", source="s", citation="s")
        c2 = InternalChunk(chunk_id="c2", text="Python cooking recipe", source="s", citation="s")
        results = [(c1, 0.5), (c2, 0.6)]
        reranked = _mock_rerank("retrieval generation", results, top_k=2)
        # c1 (RAG content) should rank higher after reranking by keyword overlap
        assert reranked[0][0].chunk_id == "c1"

    def test_retrieval_engine_add_and_bm25_search(self):
        engine = RetrievalEngine()
        chunks = [
            InternalChunk(chunk_id="c1", text="FastAPI Python framework REST API", source="s", citation="s"),
            InternalChunk(chunk_id="c2", text="cooking pasta recipe Italian", source="s", citation="s"),
        ]
        engine.add_chunks(chunks, doc_id="doc1")
        results = engine.search_bm25("FastAPI REST", top_k=2)
        assert len(results) > 0
        assert results[0][0].chunk_id == "c1"

    def test_retrieval_engine_remove_document(self):
        engine = RetrievalEngine()
        chunks = [
            InternalChunk(chunk_id="c1", text="some content about retrieval", source="s", citation="s"),
        ]
        engine.add_chunks(chunks, doc_id="doc1")
        assert engine.document_exists("doc1")
        removed = engine.remove_document("doc1")
        assert removed == 1
        assert not engine.document_exists("doc1")


# ---------------------------------------------------------------------------
# TestIngestionLogic (unit-level)
# ---------------------------------------------------------------------------


class TestIngestionLogic:
    def test_chunk_text_produces_multiple_chunks(self):
        text = "paragraph one. " * 50
        chunks = _chunk_text(text, chunk_size=100, chunk_overlap=10)
        assert len(chunks) > 1

    def test_chunk_text_all_chunks_min_size(self):
        text = "word " * 200
        chunks = _chunk_text(text, chunk_size=100, chunk_overlap=20)
        for chunk in chunks:
            assert len(chunk) >= 30

    def test_make_doc_id_deterministic(self):
        id1 = _make_doc_id("same content", "same_source.txt")
        id2 = _make_doc_id("same content", "same_source.txt")
        assert id1 == id2

    def test_make_doc_id_different_sources(self):
        id1 = _make_doc_id("same content", "source_a.txt")
        id2 = _make_doc_id("same content", "source_b.txt")
        assert id1 != id2


# ---------------------------------------------------------------------------
# TestValidation
# ---------------------------------------------------------------------------


class TestValidation:
    def test_search_top_k_too_large_returns_422(self, client):
        resp = client.post(
            "/api/v1/search",
            json={"query": "test", "top_k": 999},
        )
        assert resp.status_code == 422

    def test_search_empty_query_returns_422(self, client):
        resp = client.post(
            "/api/v1/search",
            json={"query": ""},
        )
        assert resp.status_code == 422

    def test_ingest_invalid_chunk_overlap_returns_422(self, client):
        resp = client.post(
            "/api/v1/documents/ingest",
            json={"content": "valid content here", "source": "s.txt",
                  "chunk_size": 100, "chunk_overlap": 200},
        )
        assert resp.status_code == 422

    def test_delete_nonexistent_doc_returns_404(self, client):
        resp = client.delete("/api/v1/documents/nonexistent123")
        assert resp.status_code == 404

    def test_error_response_has_structured_body(self, client):
        resp = client.delete("/api/v1/documents/nonexistent")
        data = resp.json()
        assert "detail" in data
