"""
RAG Pipeline — orchestrates all pipeline stages end-to-end.

The RAGPipeline class is the single entry point for users of this library.
It wires together: loader → chunker → embedder → vectorstore → generator.

Key features:
  - Index one or multiple documents with a single call.
  - Ask a question and get back a QAResult with citations.
  - Reindex: re-process a document and update the vector store in-place.
  - Retrieval diagnostics: inspect what was retrieved and why.
  - Document listing: see what's currently indexed.
  - Works fully offline with the MOCK embedding + LLM providers.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

from doc_qa.chunker import chunk_document
from doc_qa.embedder import Embedder
from doc_qa.generator import Generator
from doc_qa.loader import load_document, load_documents
from doc_qa.models import (
    ChunkingConfig,
    EmbeddingProvider,
    IndexingStats,
    LLMProvider,
    QAResult,
    RetrievalDiagnostics,
)
from doc_qa.vectorstore import VectorStore

logger = logging.getLogger(__name__)


class RAGPipeline:
    """End-to-end Document Q&A RAG pipeline.

    Usage:
        # Fully offline (no API keys needed)
        pipeline = RAGPipeline()
        stats = pipeline.index("data/sample_ai.txt")
        result = pipeline.ask("What is RAG?")
        print(result.display())

        # With real LLMs (requires API keys)
        pipeline = RAGPipeline(
            embedding_provider=EmbeddingProvider.GEMINI,
            llm_provider=LLMProvider.GEMINI,
        )
        stats = pipeline.index("data/whitepaper.pdf")
        result = pipeline.ask("What are the main findings?")
    """

    def __init__(
        self,
        embedding_provider: EmbeddingProvider = EmbeddingProvider.MOCK,
        llm_provider: LLMProvider = LLMProvider.MOCK,
        chunking_config: ChunkingConfig | None = None,
        persist_dir: str | Path = ".chroma_db",
        collection_name: str = "doc_qa_chunks",
        top_k: int = 5,
        embedding_model: str | None = None,
        llm_model: str | None = None,
    ) -> None:
        self.embedding_provider = embedding_provider
        self.llm_provider = llm_provider
        self.chunking_config = chunking_config or ChunkingConfig()
        self.top_k = top_k

        self._embedder = Embedder(
            provider=embedding_provider,
            model_name=embedding_model,
        )
        self._generator = Generator(
            provider=llm_provider,
            model_name=llm_model,
        )
        self._store = VectorStore(
            persist_dir=persist_dir,
            collection_name=collection_name,
        )

        logger.info(
            "RAGPipeline ready: embed=%s llm=%s chunk_size=%d",
            embedding_provider,
            llm_provider,
            self.chunking_config.chunk_size,
        )

    # ------------------------------------------------------------------
    # Indexing
    # ------------------------------------------------------------------

    def index(
        self,
        path: str | Path,
        reindex: bool = False,
    ) -> IndexingStats:
        """Load, chunk, embed, and store a single document.

        Args:
            path:    Path to the document (PDF, TXT, or HTML).
            reindex: If True, delete existing chunks before re-adding.

        Returns:
            IndexingStats with counts and timing.
        """
        t0 = time.monotonic()
        stats = IndexingStats(chunking_config=self.chunking_config)

        try:
            doc = load_document(path)
            stats.documents_indexed = 1

            # Check for existing doc and handle reindexing
            overwrite_ids = None
            if self._store.document_exists(doc.doc_id):
                if reindex:
                    logger.info("Reindexing document: %s", doc.doc_id)
                    overwrite_ids = [doc.doc_id]
                else:
                    logger.info(
                        "Document already indexed: %s (use reindex=True to update)",
                        doc.doc_id,
                    )
                    # Still return stats showing the existing state
                    stats.chunks_stored = self._store.count()
                    stats.indexing_time_ms = (time.monotonic() - t0) * 1000
                    return stats

            # Chunk
            chunks = chunk_document(doc, self.chunking_config)
            stats.chunks_created = len(chunks)

            # Embed
            vectors = self._embedder.embed_chunks(chunks)
            stats.embeddings_generated = len(vectors)

            # Store
            stored = self._store.add_chunks(chunks, vectors, overwrite_doc_ids=overwrite_ids)
            stats.chunks_stored = stored
            stats.collection_name = self._store.collection_name

        except Exception as exc:
            logger.error("Indexing failed for %s: %s", path, exc)
            stats.errors.append(str(exc))

        stats.indexing_time_ms = (time.monotonic() - t0) * 1000
        logger.info("Indexed %s in %.0fms", path, stats.indexing_time_ms)
        return stats

    def index_many(
        self,
        paths: list[str | Path],
        reindex: bool = False,
    ) -> IndexingStats:
        """Index multiple documents, accumulating statistics.

        Documents that fail are logged but do not stop the batch.
        """
        t0 = time.monotonic()
        combined = IndexingStats(chunking_config=self.chunking_config)
        combined.collection_name = self._store.collection_name

        for path in paths:
            stats = self.index(path, reindex=reindex)
            combined.documents_indexed += stats.documents_indexed
            combined.chunks_created += stats.chunks_created
            combined.chunks_stored += stats.chunks_stored
            combined.embeddings_generated += stats.embeddings_generated
            combined.errors.extend(stats.errors)

        combined.indexing_time_ms = (time.monotonic() - t0) * 1000
        return combined

    # ------------------------------------------------------------------
    # Querying
    # ------------------------------------------------------------------

    def ask(
        self,
        question: str,
        top_k: int | None = None,
        return_diagnostics: bool = False,
    ) -> QAResult:
        """Ask a question and get a cited answer.

        Args:
            question:          The natural-language question.
            top_k:             Number of chunks to retrieve (default: self.top_k).
            return_diagnostics: If True, attach retrieval diagnostics to the result.

        Returns:
            QAResult with answer, source passages, and confidence score.
        """
        pipeline_start = time.monotonic()
        k = top_k or self.top_k

        # Embed the query
        query_vector = self._embedder.embed_query(question)

        # Retrieve relevant chunks
        results, diag = self._store.search(query_vector, top_k=k)
        diag = diag.model_copy(
            update={
                "query": question,
                "embedding_provider": self._embedder.provider.value,
            }
        )

        # Generate answer
        qa_result = self._generator.generate(
            question=question,
            results=results,
            diagnostics=diag if return_diagnostics else None,
            pipeline_start_time=pipeline_start,
        )

        logger.info(
            "Q: %r → confidence=%.2f sources=%d",
            question[:60],
            qa_result.confidence,
            len(qa_result.source_passages),
        )
        return qa_result

    def retrieve(
        self,
        query: str,
        top_k: int | None = None,
    ) -> tuple[list, RetrievalDiagnostics]:
        """Retrieve relevant chunks without generating an answer.

        Useful for retrieval evaluation and debugging.
        """
        k = top_k or self.top_k
        query_vector = self._embedder.embed_query(query)
        results, diag = self._store.search(query_vector, top_k=k)
        diag = diag.model_copy(
            update={
                "query": query,
                "embedding_provider": self._embedder.provider.value,
            }
        )
        return results, diag

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    def list_indexed_documents(self) -> list[str]:
        """Return a list of source file paths currently in the index."""
        return self._store.list_sources()

    def index_size(self) -> int:
        """Return total number of chunks in the vector store."""
        return self._store.count()

    def clear_index(self) -> None:
        """Remove all documents from the vector store."""
        self._store.clear()
        logger.info("Index cleared")

    @property
    def chunking_strategy(self) -> str:
        return self.chunking_config.strategy.value

    @property
    def chunk_size(self) -> int:
        return self.chunking_config.chunk_size

    def __repr__(self) -> str:
        return (
            f"RAGPipeline("
            f"embed={self.embedding_provider.value}, "
            f"llm={self.llm_provider.value}, "
            f"chunk_size={self.chunk_size}, "
            f"indexed={self._store.count() if self._store._initialised else '?'})"
        )
