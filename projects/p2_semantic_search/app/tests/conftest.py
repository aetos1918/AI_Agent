"""
Shared pytest fixtures for the Document Q&A RAG tests.

All fixtures use in-memory or temporary storage — no real API calls,
no network access, no persistent ChromaDB directories left behind.

Fixture hierarchy:
  sample_text         → plain text string (no I/O)
  sample_document     → Document object (no I/O)
  tmp_txt_file        → real .txt file on disk (tmp_path scoped)
  tmp_html_file       → real .html file on disk
  sample_chunks       → list[Chunk] from sample_document
  mock_embedder       → Embedder(MOCK)
  mock_vectors        → list[Vector] for sample_chunks
  tmp_vector_store    → VectorStore pointing at tmp_path
  indexed_store       → VectorStore with sample_chunks already added
  mock_pipeline       → RAGPipeline(MOCK) with tmp_path DB
  indexed_pipeline    → mock_pipeline with sample_txt indexed
"""

from __future__ import annotations

import pytest

from doc_qa.chunker import chunk_document
from doc_qa.embedder import Embedder
from doc_qa.models import (
    ChunkingConfig,
    ChunkStrategy,
    Document,
    DocumentMetadata,
    DocumentType,
    EmbeddingProvider,
    LLMProvider,
)
from doc_qa.pipeline import RAGPipeline
from doc_qa.vectorstore import VectorStore

# ---------------------------------------------------------------------------
# Text / Document fixtures
# ---------------------------------------------------------------------------

SAMPLE_TEXT = """
Retrieval-Augmented Generation (RAG) is an AI architecture that enhances
language model outputs by retrieving relevant information from documents.

RAG works in two stages. The indexing stage converts documents into
embeddings stored in a vector database. The retrieval stage embeds the
query and finds the most similar document chunks.

Embeddings are dense vector representations of text. Similar texts have
high cosine similarity. ChromaDB is a vector database that supports
efficient similarity search with persistent storage.

Chunking splits documents into overlapping text segments before embedding.
Smaller chunk sizes provide more precise retrieval. Larger chunks provide
more context per result.

The key advantage of RAG is grounding answers in source documents,
reducing hallucinations and enabling source citations.
"""


@pytest.fixture()
def sample_text() -> str:
    return SAMPLE_TEXT.strip()


@pytest.fixture()
def sample_document(sample_text: str) -> Document:
    return Document(
        doc_id="testdoc000001",
        content=sample_text,
        metadata=DocumentMetadata(
            source_path="/fake/test_doc.txt",
            document_type=DocumentType.TXT,
            title="Test Document",
            word_count=len(sample_text.split()),
            page_count=1,
            file_size_bytes=len(sample_text.encode()),
        ),
    )


@pytest.fixture()
def tmp_txt_file(tmp_path, sample_text: str):
    """Write sample text to a real .txt file and return the path."""
    p = tmp_path / "test_doc.txt"
    p.write_text(sample_text, encoding="utf-8")
    return p


@pytest.fixture()
def tmp_html_file(tmp_path):
    """Write sample HTML to a real .html file and return the path."""
    html = """<!DOCTYPE html>
<html>
<head><title>RAG Test Document</title></head>
<body>
<h1>Introduction to RAG</h1>
<p>Retrieval-Augmented Generation enhances language models with document retrieval.</p>
<p>Embeddings represent text as dense numerical vectors for semantic search.</p>
<p>ChromaDB is an open-source vector database for similarity search.</p>
</body>
</html>"""
    p = tmp_path / "test_doc.html"
    p.write_text(html, encoding="utf-8")
    return p


# ---------------------------------------------------------------------------
# Chunking fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def default_config() -> ChunkingConfig:
    return ChunkingConfig(
        strategy=ChunkStrategy.RECURSIVE,
        chunk_size=200,
        chunk_overlap=20,
        min_chunk_size=30,
    )


@pytest.fixture()
def sample_chunks(sample_document: Document, default_config: ChunkingConfig):
    return chunk_document(sample_document, default_config)


# ---------------------------------------------------------------------------
# Embedding fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def mock_embedder() -> Embedder:
    return Embedder(provider=EmbeddingProvider.MOCK)


@pytest.fixture()
def mock_vectors(mock_embedder: Embedder, sample_chunks):
    return mock_embedder.embed_chunks(sample_chunks)


# ---------------------------------------------------------------------------
# VectorStore fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def tmp_vector_store(tmp_path) -> VectorStore:
    """VectorStore backed by a temporary directory (cleaned up after test)."""
    store = VectorStore(
        persist_dir=str(tmp_path / "chroma"),
        collection_name="test_collection",
    )
    return store


@pytest.fixture()
def indexed_store(tmp_vector_store: VectorStore, sample_chunks, mock_vectors):
    """VectorStore that already has sample_chunks indexed."""
    tmp_vector_store.add_chunks(sample_chunks, mock_vectors)
    return tmp_vector_store


# ---------------------------------------------------------------------------
# Pipeline fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def mock_pipeline(tmp_path) -> RAGPipeline:
    """RAGPipeline using MOCK providers with a temporary ChromaDB."""
    return RAGPipeline(
        embedding_provider=EmbeddingProvider.MOCK,
        llm_provider=LLMProvider.MOCK,
        chunking_config=ChunkingConfig(
            strategy=ChunkStrategy.RECURSIVE,
            chunk_size=200,
            chunk_overlap=20,
        ),
        persist_dir=str(tmp_path / "pipeline_chroma"),
        collection_name="pipeline_test",
        top_k=3,
    )


@pytest.fixture()
def indexed_pipeline(mock_pipeline: RAGPipeline, tmp_txt_file) -> RAGPipeline:
    """RAGPipeline with the sample TXT already indexed."""
    mock_pipeline.index(tmp_txt_file)
    return mock_pipeline
