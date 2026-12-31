"""
Unit tests for the embedder and end-to-end pipeline (offline/mock only).

These tests require no API keys and no network access.
ChromaDB tests use temporary directories cleaned up by pytest.

Test classes:
  TestMockEmbedder       - mock embedding properties and consistency
  TestCosineSimularity   - cosine similarity utility
  TestPipelineIndexing   - RAGPipeline.index() with mock providers
  TestPipelineQuerying   - RAGPipeline.ask() with mock providers
  TestPipelineRetrieval  - RAGPipeline.retrieve() diagnostics
  TestPipelineReindex    - document reindexing support
"""

from __future__ import annotations

import math

import pytest

from doc_qa.embedder import Embedder, cosine_similarity, mock_embed_batch
from doc_qa.models import ChunkingConfig, ChunkStrategy, EmbeddingProvider, LLMProvider
from doc_qa.pipeline import RAGPipeline


# ---------------------------------------------------------------------------
# TestMockEmbedder
# ---------------------------------------------------------------------------


class TestMockEmbedder:
    def test_embed_single_text_returns_list(self):
        embedder = Embedder(EmbeddingProvider.MOCK)
        vec = embedder.embed_query("Hello world")
        assert isinstance(vec, list)
        assert len(vec) > 0

    def test_embedding_dimension_is_384(self):
        embedder = Embedder(EmbeddingProvider.MOCK)
        vec = embedder.embed_query("test")
        assert len(vec) == 384

    def test_embedding_is_unit_vector(self):
        embedder = Embedder(EmbeddingProvider.MOCK)
        vec = embedder.embed_query("normalisation test")
        magnitude = math.sqrt(sum(x * x for x in vec))
        assert abs(magnitude - 1.0) < 0.001

    def test_same_text_same_vector(self):
        embedder = Embedder(EmbeddingProvider.MOCK)
        vec1 = embedder.embed_query("deterministic embedding")
        vec2 = embedder.embed_query("deterministic embedding")
        assert vec1 == vec2

    def test_different_texts_different_vectors(self):
        embedder = Embedder(EmbeddingProvider.MOCK)
        vec1 = embedder.embed_query("machine learning models")
        vec2 = embedder.embed_query("cooking recipes for dinner")
        assert vec1 != vec2

    def test_embed_chunks_returns_correct_count(self, sample_chunks):
        embedder = Embedder(EmbeddingProvider.MOCK)
        vectors = embedder.embed_chunks(sample_chunks)
        assert len(vectors) == len(sample_chunks)

    def test_embed_empty_list_returns_empty(self):
        embedder = Embedder(EmbeddingProvider.MOCK)
        result = embedder.embed_texts([])
        assert result == []

    def test_similar_texts_have_higher_similarity(self):
        embedder = Embedder(EmbeddingProvider.MOCK)
        vec_rag = embedder.embed_query("retrieval augmented generation RAG")
        vec_rag2 = embedder.embed_query("retrieval augmented generation documents")
        vec_unrelated = embedder.embed_query("bicycle wheel repair")

        sim_related = cosine_similarity(vec_rag, vec_rag2)
        sim_unrelated = cosine_similarity(vec_rag, vec_unrelated)
        assert sim_related > sim_unrelated


class TestCosineSimilarity:
    def test_identical_vectors_give_1(self):
        v = [1.0, 0.0, 0.0]
        assert abs(cosine_similarity(v, v) - 1.0) < 1e-6

    def test_orthogonal_vectors_give_0(self):
        v1 = [1.0, 0.0, 0.0]
        v2 = [0.0, 1.0, 0.0]
        assert abs(cosine_similarity(v1, v2)) < 1e-6

    def test_dimension_mismatch_raises(self):
        with pytest.raises(ValueError):
            cosine_similarity([1.0, 2.0], [1.0, 2.0, 3.0])

    def test_result_bounded_between_neg1_and_1(self):
        import random
        random.seed(42)
        v1 = [random.uniform(-1, 1) for _ in range(50)]
        v2 = [random.uniform(-1, 1) for _ in range(50)]
        sim = cosine_similarity(v1, v2)
        assert -1.0 <= sim <= 1.0


# ---------------------------------------------------------------------------
# TestPipelineIndexing
# ---------------------------------------------------------------------------


class TestPipelineIndexing:
    def test_index_returns_stats(self, mock_pipeline, tmp_txt_file):
        stats = mock_pipeline.index(tmp_txt_file)
        assert stats.documents_indexed == 1
        assert stats.chunks_created > 0
        assert stats.embeddings_generated > 0
        assert stats.chunks_stored > 0

    def test_index_stats_counts_match(self, mock_pipeline, tmp_txt_file):
        stats = mock_pipeline.index(tmp_txt_file)
        assert stats.chunks_created == stats.embeddings_generated
        assert stats.chunks_stored == stats.chunks_created

    def test_index_stores_chunks_in_vectorstore(self, mock_pipeline, tmp_txt_file):
        mock_pipeline.index(tmp_txt_file)
        assert mock_pipeline.index_size() > 0

    def test_index_html_file(self, mock_pipeline, tmp_html_file):
        stats = mock_pipeline.index(tmp_html_file)
        assert stats.documents_indexed == 1
        assert stats.chunks_created > 0

    def test_index_missing_file_records_error(self, mock_pipeline, tmp_path):
        stats = mock_pipeline.index(tmp_path / "nonexistent.txt")
        assert len(stats.errors) > 0
        assert stats.documents_indexed == 0

    def test_reindex_replaces_existing(self, mock_pipeline, tmp_txt_file):
        stats1 = mock_pipeline.index(tmp_txt_file)
        count_after_first = mock_pipeline.index_size()
        # Reindex should replace, not add again
        stats2 = mock_pipeline.index(tmp_txt_file, reindex=True)
        count_after_second = mock_pipeline.index_size()
        assert count_after_first == count_after_second

    def test_no_reindex_skips_duplicate(self, mock_pipeline, tmp_txt_file):
        mock_pipeline.index(tmp_txt_file)
        count_after_first = mock_pipeline.index_size()
        # Without reindex=True, same doc should be skipped
        mock_pipeline.index(tmp_txt_file, reindex=False)
        count_after_second = mock_pipeline.index_size()
        assert count_after_first == count_after_second

    def test_index_many_accumulates_stats(self, mock_pipeline, tmp_path, sample_text):
        p1 = tmp_path / "doc1.txt"
        p2 = tmp_path / "doc2.txt"
        p1.write_text(sample_text, encoding="utf-8")
        p2.write_text("Different content about Python and testing frameworks.", encoding="utf-8")
        stats = mock_pipeline.index_many([p1, p2])
        assert stats.documents_indexed == 2

    def test_list_indexed_documents(self, indexed_pipeline, tmp_txt_file):
        sources = indexed_pipeline.list_indexed_documents()
        assert len(sources) >= 1
        # At least one source should reference our test file name
        source_names = [s.split("/")[-1].split("\\")[-1] for s in sources]
        assert any("test_doc" in name for name in source_names)

    def test_clear_index_empties_store(self, indexed_pipeline):
        assert indexed_pipeline.index_size() > 0
        indexed_pipeline.clear_index()
        assert indexed_pipeline.index_size() == 0


# ---------------------------------------------------------------------------
# TestPipelineQuerying
# ---------------------------------------------------------------------------


class TestPipelineQuerying:
    def test_ask_returns_qa_result(self, indexed_pipeline):
        result = indexed_pipeline.ask("What is RAG?")
        assert result is not None
        assert result.question == "What is RAG?"
        assert result.answer

    def test_answer_is_non_empty(self, indexed_pipeline):
        result = indexed_pipeline.ask("What are embeddings?")
        assert len(result.answer) > 10

    def test_source_passages_returned(self, indexed_pipeline):
        result = indexed_pipeline.ask("What is RAG?")
        assert len(result.source_passages) > 0

    def test_source_passages_have_citations(self, indexed_pipeline):
        result = indexed_pipeline.ask("What is an embedding?")
        for sp in result.source_passages:
            assert sp.citation
            assert sp.chunk_id

    def test_confidence_is_between_0_and_1(self, indexed_pipeline):
        result = indexed_pipeline.ask("What is RAG?")
        assert 0.0 <= result.confidence <= 1.0

    def test_unrelated_question_reports_low_confidence_or_not_found(self, indexed_pipeline):
        result = indexed_pipeline.ask(
            "What is the capital of Mars? This has nothing to do with AI."
        )
        # Either confidence is low or answer_found is False
        assert result.confidence < 0.8 or not result.answer_found

    def test_llm_provider_in_result(self, indexed_pipeline):
        result = indexed_pipeline.ask("What is RAG?")
        assert result.llm_provider == "mock"

    def test_timing_is_positive(self, indexed_pipeline):
        result = indexed_pipeline.ask("What is a vector database?")
        assert result.total_pipeline_time_ms > 0

    def test_diagnostics_attached_when_requested(self, indexed_pipeline):
        result = indexed_pipeline.ask("What is RAG?", return_diagnostics=True)
        assert result.diagnostics is not None
        assert result.diagnostics.query == "What is RAG?"

    def test_diagnostics_not_attached_by_default(self, indexed_pipeline):
        result = indexed_pipeline.ask("What is RAG?")
        assert result.diagnostics is None

    def test_display_method_returns_string(self, indexed_pipeline):
        result = indexed_pipeline.ask("What is RAG?")
        display = result.display()
        assert isinstance(display, str)
        assert "Q:" in display
        assert "A:" in display


# ---------------------------------------------------------------------------
# TestPipelineRetrieval
# ---------------------------------------------------------------------------


class TestPipelineRetrieval:
    def test_retrieve_returns_results_and_diagnostics(self, indexed_pipeline):
        results, diag = indexed_pipeline.retrieve("What is RAG?")
        assert isinstance(results, list)
        assert diag is not None

    def test_retrieve_top_k_respected(self, indexed_pipeline):
        results, _ = indexed_pipeline.retrieve("embeddings", top_k=2)
        assert len(results) <= 2

    def test_results_ranked_by_score(self, indexed_pipeline):
        results, _ = indexed_pipeline.retrieve("What is RAG?")
        for i in range(len(results) - 1):
            assert results[i].score >= results[i + 1].score

    def test_diagnostics_contain_query(self, indexed_pipeline):
        query = "What is a vector database?"
        _, diag = indexed_pipeline.retrieve(query)
        assert diag.query == query

    def test_diagnostics_index_size_positive(self, indexed_pipeline):
        _, diag = indexed_pipeline.retrieve("test")
        assert diag.total_chunks_in_index > 0

    def test_diagnostics_summary_is_string(self, indexed_pipeline):
        _, diag = indexed_pipeline.retrieve("RAG")
        summary = diag.summary()
        assert isinstance(summary, str)
        assert "Results:" in summary
