"""
Tests for Project 3: Production RAG Pipeline
Run with: pytest tests/ -v
"""
import asyncio
import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from pipeline import (
    Document, RetrievedChunk, RAGResult,
    RecursiveTextSplitter, MockEmbedder, InMemoryVectorStore,
    BM25Retriever, reciprocal_rank_fusion, MockGenerator, RAGPipeline,
    build_pipeline_from_text
)

# ---------------------------------------------------------------------------
# Test RecursiveTextSplitter
# ---------------------------------------------------------------------------

class TestRecursiveTextSplitter:
    def setup_method(self):
        self.splitter = RecursiveTextSplitter(chunk_size=200, chunk_overlap=20)

    def test_splits_long_text(self):
        text = "Sentence one. " * 50
        docs = self.splitter.split(text)
        assert len(docs) > 1
        for doc in docs:
            assert len(doc.content) <= 220  # chunk_size + small buffer

    def test_preserves_metadata(self):
        docs = self.splitter.split("Short text.", metadata={"source": "test.txt"})
        assert len(docs) >= 1
        assert docs[0].metadata["source"] == "test.txt"

    def test_empty_text_returns_empty(self):
        docs = self.splitter.split("")
        assert docs == []

    def test_short_text_single_chunk(self):
        docs = self.splitter.split("Short text.")
        assert len(docs) == 1
        assert docs[0].content == "Short text."

    def test_chunk_index_in_metadata(self):
        text = "Word " * 200
        docs = self.splitter.split(text)
        for i, doc in enumerate(docs):
            assert doc.metadata["chunk_index"] == i

    def test_doc_id_deterministic(self):
        doc = Document(content="Hello world")
        doc2 = Document(content="Hello world")
        assert doc.doc_id == doc2.doc_id

    def test_different_content_different_id(self):
        doc1 = Document(content="Hello world")
        doc2 = Document(content="Different content")
        assert doc1.doc_id != doc2.doc_id


# ---------------------------------------------------------------------------
# Test MockEmbedder
# ---------------------------------------------------------------------------

class TestMockEmbedder:
    def setup_method(self):
        self.embedder = MockEmbedder(dimensions=64)

    def test_embed_returns_correct_dimensions(self):
        vec = self.embedder.embed("hello world")
        assert len(vec) == 64

    def test_embed_normalized(self):
        import math
        vec = self.embedder.embed("hello world")
        norm = math.sqrt(sum(v * v for v in vec))
        assert abs(norm - 1.0) < 1e-6 or norm == 0.0

    def test_similar_texts_closer(self):
        import math
        v1 = self.embedder.embed("bluetooth connection protocol")
        v2 = self.embedder.embed("bluetooth wireless protocol")
        v3 = self.embedder.embed("quantum physics nuclear")

        def cos_sim(a, b):
            dot = sum(x * y for x, y in zip(a, b))
            na = math.sqrt(sum(x*x for x in a))
            nb = math.sqrt(sum(x*x for x in b))
            return dot / (na * nb) if na > 0 and nb > 0 else 0.0

        sim_12 = cos_sim(v1, v2)
        sim_13 = cos_sim(v1, v3)
        assert sim_12 > sim_13

    @pytest.mark.asyncio
    async def test_embed_async(self):
        vec = await self.embedder.embed_async("test text")
        assert len(vec) == 64

    @pytest.mark.asyncio
    async def test_embed_batch(self):
        texts = ["text one", "text two", "text three"]
        vecs = await self.embedder.embed_batch(texts)
        assert len(vecs) == 3
        for v in vecs:
            assert len(v) == 64


# ---------------------------------------------------------------------------
# Test InMemoryVectorStore
# ---------------------------------------------------------------------------

class TestInMemoryVectorStore:
    def setup_method(self):
        self.store = InMemoryVectorStore()
        self.embedder = MockEmbedder(dimensions=32)

    def test_empty_store_len(self):
        assert len(self.store) == 0

    def test_add_and_len(self):
        emb = self.embedder.embed("test")
        chunk = RetrievedChunk("id1", "test content", {}, 0.0)
        self.store.add(emb, chunk)
        assert len(self.store) == 1

    def test_search_returns_results(self):
        texts = ["bluetooth connection", "wifi networking", "audio codec"]
        for text in texts:
            emb = self.embedder.embed(text)
            chunk = RetrievedChunk(text[:8], text, {}, 0.0)
            self.store.add(emb, chunk)

        query_emb = self.embedder.embed("bluetooth")
        results = self.store.search(query_emb, k=2)
        assert len(results) == 2
        # bluetooth content should rank highest
        assert "bluetooth" in results[0].content.lower()

    def test_search_scores_descending(self):
        for i in range(5):
            emb = self.embedder.embed(f"document {i}")
            chunk = RetrievedChunk(f"id{i}", f"document {i}", {}, 0.0)
            self.store.add(emb, chunk)
        query_emb = self.embedder.embed("document")
        results = self.store.search(query_emb, k=5)
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True)


# ---------------------------------------------------------------------------
# Test BM25Retriever
# ---------------------------------------------------------------------------

class TestBM25Retriever:
    def setup_method(self):
        self.bm25 = BM25Retriever()
        self.chunks = [
            RetrievedChunk("1", "bluetooth connection protocol HCI", {}, 0.0),
            RetrievedChunk("2", "wifi networking IEEE standard", {}, 0.0),
            RetrievedChunk("3", "audio codec SBC AAC encoding", {}, 0.0),
        ]
        self.bm25.add_documents(self.chunks)

    def test_search_returns_ranked_results(self):
        results = self.bm25.search("bluetooth HCI")
        assert len(results) > 0
        assert results[0].doc_id == "1"

    def test_scores_descending(self):
        results = self.bm25.search("audio codec")
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_irrelevant_query_low_score(self):
        results = self.bm25.search("quantum physics")
        # All scores should be 0 for completely irrelevant query
        assert all(r.score == 0.0 for r in results)


# ---------------------------------------------------------------------------
# Test RRF
# ---------------------------------------------------------------------------

class TestRRF:
    def test_rrf_merges_lists(self):
        c1 = RetrievedChunk("a", "content a", {}, 0.9)
        c2 = RetrievedChunk("b", "content b", {}, 0.8)
        c3 = RetrievedChunk("c", "content c", {}, 0.7)

        list1 = [c1, c2, c3]
        list2 = [c2, c1, c3]

        fused = reciprocal_rank_fusion([list1, list2])
        # c1 and c2 appear in both lists, should rank above c3
        top_ids = {r.doc_id for r in fused[:2]}
        assert "a" in top_ids and "b" in top_ids

    def test_rrf_no_duplicates(self):
        c1 = RetrievedChunk("a", "content a", {}, 0.9)
        c2 = RetrievedChunk("b", "content b", {}, 0.8)
        list1 = [c1, c2]
        list2 = [c1, c2]
        fused = reciprocal_rank_fusion([list1, list2])
        ids = [r.doc_id for r in fused]
        assert len(ids) == len(set(ids))

    def test_rrf_scores_descending(self):
        chunks = [RetrievedChunk(str(i), f"content {i}", {}, float(i)) for i in range(5)]
        fused = reciprocal_rank_fusion([chunks])
        scores = [r.score for r in fused]
        assert scores == sorted(scores, reverse=True)


# ---------------------------------------------------------------------------
# Test Full RAGPipeline (async)
# ---------------------------------------------------------------------------

SAMPLE_TEXT = """
Bluetooth is a wireless technology standard for exchanging data over short distances.
The HCI (Host Controller Interface) protocol provides a command interface to the Bluetooth controller.
Classic Bluetooth supports audio codecs including SBC, AAC, and aptX for high-quality audio streaming.
Bluetooth Low Energy (BLE) is designed for low-power applications and IoT devices.
The A2DP profile enables streaming of high-quality audio from a source to a sink device.
HFP (Hands-Free Profile) enables mobile phones to be used with car speaker systems.
"""


class TestRAGPipeline:
    @pytest.mark.asyncio
    async def test_index_returns_chunk_count(self):
        pipeline = RAGPipeline()
        splitter = RecursiveTextSplitter(chunk_size=200)
        docs = splitter.split(SAMPLE_TEXT)
        n = await pipeline.index(docs)
        assert n == len(docs)
        assert n > 0

    @pytest.mark.asyncio
    async def test_query_before_index(self):
        pipeline = RAGPipeline()
        result = await pipeline.query("What is Bluetooth?")
        assert "index" in result.answer.lower() or "no documents" in result.answer.lower()

    @pytest.mark.asyncio
    async def test_query_returns_sources(self):
        pipeline = await build_pipeline_from_text(SAMPLE_TEXT)
        result = await pipeline.query("What is HCI?")
        assert isinstance(result, RAGResult)
        assert len(result.sources) > 0

    @pytest.mark.asyncio
    async def test_query_sources_have_scores(self):
        pipeline = await build_pipeline_from_text(SAMPLE_TEXT)
        result = await pipeline.query("Bluetooth audio codec")
        for source in result.sources:
            assert source.score >= 0.0

    @pytest.mark.asyncio
    async def test_build_pipeline_from_text(self):
        pipeline = await build_pipeline_from_text(SAMPLE_TEXT)
        assert len(pipeline.vector_store) > 0

    @pytest.mark.asyncio
    async def test_multiple_queries(self):
        pipeline = await build_pipeline_from_text(SAMPLE_TEXT)
        questions = ["What is BLE?", "What is A2DP?", "What is HFP?"]
        for q in questions:
            result = await pipeline.query(q)
            assert result.question == q
            assert isinstance(result.answer, str)
            assert len(result.answer) > 10


# ---------------------------------------------------------------------------
# Integration test: verify retrieval relevance
# ---------------------------------------------------------------------------

class TestRetrievalRelevance:
    @pytest.mark.asyncio
    async def test_hci_query_retrieves_hci_content(self):
        pipeline = await build_pipeline_from_text(SAMPLE_TEXT)
        result = await pipeline.query("HCI protocol")
        # At least one source should mention HCI
        hci_sources = [s for s in result.sources if "HCI" in s.content or "hci" in s.content.lower()]
        assert len(hci_sources) > 0

    @pytest.mark.asyncio
    async def test_audio_query_retrieves_audio_content(self):
        pipeline = await build_pipeline_from_text(SAMPLE_TEXT)
        result = await pipeline.query("audio streaming codec")
        audio_sources = [s for s in result.sources
                        if any(w in s.content.lower() for w in ["audio", "codec", "sbc", "aac"])]
        assert len(audio_sources) > 0
