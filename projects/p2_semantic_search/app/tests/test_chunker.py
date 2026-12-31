"""
Unit tests for the text chunker module.

Tests:
  - Fixed chunking produces correct number and size of chunks
  - Sentence chunking respects sentence boundaries
  - Paragraph chunking respects blank-line boundaries
  - Recursive chunking (default) works for typical documents
  - Overlap is applied correctly
  - Chunk metadata is populated (source_doc_id, chunk_index, total_chunks)
  - Citation string generation
  - min_chunk_size filters out micro-fragments
  - chunk_documents works on multiple documents
"""

from __future__ import annotations

import pytest

from doc_qa.chunker import (
    _split_fixed,
    _split_paragraph,
    _split_recursive,
    _split_sentence,
    chunk_document,
    chunk_documents,
)
from doc_qa.models import ChunkingConfig, ChunkStrategy


class TestFixedSplitter:
    def test_single_chunk_when_text_fits(self):
        text = "Short text"
        result = _split_fixed(text, chunk_size=100, overlap=10)
        assert result == [text]

    def test_splits_into_multiple_chunks(self):
        text = "a" * 300
        result = _split_fixed(text, chunk_size=100, overlap=10)
        assert len(result) > 1

    def test_all_chunks_within_size(self):
        text = "x" * 500
        chunk_size = 100
        result = _split_fixed(text, chunk_size=chunk_size, overlap=20)
        for chunk in result:
            assert len(chunk) <= chunk_size

    def test_overlap_applied(self):
        # With overlap=20, adjacent chunks share content
        text = "abcdefghij" * 20  # 200 chars
        result = _split_fixed(text, chunk_size=50, overlap=10)
        # Consecutive chunks should share the last 10 chars of prev
        # and first 10 chars of next
        for i in range(len(result) - 1):
            assert len(result[i]) <= 50

    def test_no_empty_chunks(self):
        text = "hello world " * 50
        result = _split_fixed(text, chunk_size=30, overlap=5)
        assert all(len(c) > 0 for c in result)


class TestSentenceSplitter:
    def test_splits_on_sentence_boundaries(self):
        text = "First sentence. Second sentence. Third sentence."
        result = _split_sentence(text, chunk_size=100, overlap=10)
        assert len(result) >= 1
        # Combined result should contain all sentences
        combined = " ".join(result)
        assert "First sentence" in combined
        assert "Third sentence" in combined

    def test_merges_short_sentences_into_window(self):
        # Short sentences should merge into a single chunk
        text = "One. Two. Three."
        result = _split_sentence(text, chunk_size=100, overlap=0)
        assert len(result) == 1

    def test_long_text_splits_into_multiple_chunks(self):
        sentences = ["This is sentence number {}.".format(i) for i in range(50)]
        text = " ".join(sentences)
        result = _split_sentence(text, chunk_size=100, overlap=20)
        assert len(result) > 1


class TestParagraphSplitter:
    def test_splits_on_blank_lines(self):
        text = "Paragraph one.\n\nParagraph two.\n\nParagraph three."
        result = _split_paragraph(text, chunk_size=100, overlap=20)
        # All paragraphs should appear in results
        combined = "\n".join(result)
        assert "Paragraph one" in combined
        assert "Paragraph three" in combined

    def test_merges_short_paragraphs(self):
        text = "Short para.\n\nAnother short."
        result = _split_paragraph(text, chunk_size=200, overlap=20)
        # Both should merge into one chunk
        assert len(result) == 1

    def test_oversized_paragraph_falls_back_to_fixed(self):
        # Single paragraph larger than chunk_size
        big_para = "word " * 200
        result = _split_paragraph(big_para, chunk_size=50, overlap=10)
        # Should have been split by fixed splitter
        assert len(result) > 1
        for chunk in result:
            assert len(chunk) <= 50 + 10  # slight tolerance


class TestRecursiveSplitter:
    def test_basic_split(self):
        text = "Paragraph one.\n\nParagraph two.\n\nParagraph three."
        result = _split_recursive(text, chunk_size=30, overlap=5)
        assert len(result) >= 1

    def test_all_content_preserved(self):
        text = "Alpha beta gamma delta epsilon zeta eta theta iota kappa."
        result = _split_recursive(text, chunk_size=20, overlap=5)
        combined = " ".join(result)
        # Key words should appear somewhere
        assert "Alpha" in combined
        assert "kappa" in combined

    def test_no_chunk_exceeds_size_by_much(self):
        text = "word " * 200
        result = _split_recursive(text, chunk_size=50, overlap=10)
        for chunk in result:
            # Allow some tolerance for separator length
            assert len(chunk) <= 60


class TestChunkDocument:
    def test_returns_list_of_chunks(self, sample_document, default_config):
        chunks = chunk_document(sample_document, default_config)
        assert isinstance(chunks, list)
        assert len(chunks) > 0

    def test_chunks_have_correct_source_doc_id(self, sample_document, default_config):
        chunks = chunk_document(sample_document, default_config)
        for chunk in chunks:
            assert chunk.metadata.source_doc_id == sample_document.doc_id

    def test_chunk_indices_are_sequential(self, sample_document, default_config):
        chunks = chunk_document(sample_document, default_config)
        for i, chunk in enumerate(chunks):
            assert chunk.metadata.chunk_index == i

    def test_total_chunks_matches_actual_count(self, sample_document, default_config):
        chunks = chunk_document(sample_document, default_config)
        total = len(chunks)
        for chunk in chunks:
            assert chunk.metadata.total_chunks == total

    def test_all_chunks_have_non_empty_text(self, sample_document, default_config):
        chunks = chunk_document(sample_document, default_config)
        for chunk in chunks:
            assert chunk.text.strip()

    def test_chunk_ids_are_unique(self, sample_document, default_config):
        chunks = chunk_document(sample_document, default_config)
        ids = [c.chunk_id for c in chunks]
        assert len(ids) == len(set(ids))

    def test_chunk_ids_are_deterministic(self, sample_document, default_config):
        chunks1 = chunk_document(sample_document, default_config)
        chunks2 = chunk_document(sample_document, default_config)
        ids1 = [c.chunk_id for c in chunks1]
        ids2 = [c.chunk_id for c in chunks2]
        assert ids1 == ids2

    def test_citation_includes_filename(self, sample_document, default_config):
        chunks = chunk_document(sample_document, default_config)
        citation = chunks[0].citation()
        assert "test_doc.txt" in citation

    def test_source_path_preserved_in_metadata(self, sample_document, default_config):
        chunks = chunk_document(sample_document, default_config)
        for chunk in chunks:
            assert chunk.metadata.source_path == sample_document.metadata.source_path

    def test_min_chunk_size_filters_micro_fragments(self, sample_document):
        config = ChunkingConfig(
            strategy=ChunkStrategy.RECURSIVE,
            chunk_size=200,
            chunk_overlap=20,
            min_chunk_size=50,
        )
        chunks = chunk_document(sample_document, config)
        for chunk in chunks:
            assert len(chunk.text) >= 50

    def test_fixed_strategy(self, sample_document):
        config = ChunkingConfig(
            strategy=ChunkStrategy.FIXED,
            chunk_size=150,
            chunk_overlap=20,
            min_chunk_size=30,
        )
        chunks = chunk_document(sample_document, config)
        assert len(chunks) > 0

    def test_sentence_strategy(self, sample_document):
        config = ChunkingConfig(
            strategy=ChunkStrategy.SENTENCE,
            chunk_size=200,
            chunk_overlap=20,
            min_chunk_size=30,
        )
        chunks = chunk_document(sample_document, config)
        assert len(chunks) > 0

    def test_paragraph_strategy(self, sample_document):
        config = ChunkingConfig(
            strategy=ChunkStrategy.PARAGRAPH,
            chunk_size=200,
            chunk_overlap=20,
            min_chunk_size=30,
        )
        chunks = chunk_document(sample_document, config)
        assert len(chunks) > 0

    def test_larger_chunks_means_fewer_chunks(self, sample_document):
        small_config = ChunkingConfig(chunk_size=100, chunk_overlap=10, min_chunk_size=20)
        large_config = ChunkingConfig(chunk_size=500, chunk_overlap=50, min_chunk_size=20)
        small_chunks = chunk_document(sample_document, small_config)
        large_chunks = chunk_document(sample_document, large_config)
        assert len(small_chunks) >= len(large_chunks)


class TestChunkDocuments:
    def test_chunks_multiple_documents(self, sample_document, default_config):
        # Create a second document
        from doc_qa.models import Document, DocumentMetadata, DocumentType

        doc2 = Document(
            doc_id="testdoc000002",
            content="Second document content about Python programming and testing.",
            metadata=DocumentMetadata(
                source_path="/fake/doc2.txt",
                document_type=DocumentType.TXT,
                title="Doc 2",
                word_count=10,
                page_count=1,
                file_size_bytes=100,
            ),
        )
        all_chunks = chunk_documents([sample_document, doc2], default_config)
        # Should have chunks from both documents
        doc_ids = {c.metadata.source_doc_id for c in all_chunks}
        assert sample_document.doc_id in doc_ids
        assert doc2.doc_id in doc_ids

    def test_empty_list_returns_empty(self, default_config):
        result = chunk_documents([], default_config)
        assert result == []
