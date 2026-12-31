"""
Document ingestion service: text chunking, embedding, and indexing.

This module bridges the API layer (FastAPI routes) with the retrieval
layer (BM25 + ChromaDB). It handles:

  1. Text → Document model
  2. Document → Chunks (recursive splitting)
  3. Chunks → InternalChunks (for BM25)
  4. Chunks → Vectors (embedding)
  5. Vectors → ChromaDB
  6. InternalChunks → BM25 index

Design: pure functions + a stateless IngestionService class.
The service itself holds no state — all state lives in AppState.
This makes it trivially testable with any AppState mock.
"""

from __future__ import annotations

import hashlib
import logging
import re
import time
from dataclasses import dataclass
from typing import Any

from knowledge_api.retrieval import InternalChunk, RetrievalEngine

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Minimal internal models (avoid importing P2 models when not available)
# ---------------------------------------------------------------------------


@dataclass
class IngestResult:
    doc_id: str
    title: str
    source: str
    chunks_created: int
    word_count: int
    already_indexed: bool
    indexing_time_ms: float


# ---------------------------------------------------------------------------
# Text utilities
# ---------------------------------------------------------------------------


def _make_doc_id(content: str, source: str) -> str:
    """SHA-256 doc ID from content + source."""
    combined = f"{source}::{content[:256]}"
    return hashlib.sha256(combined.encode()).hexdigest()[:12]


def _chunk_text(
    text: str,
    chunk_size: int = 512,
    chunk_overlap: int = 64,
) -> list[str]:
    """Recursive character splitter (same logic as P2 chunker, standalone)."""
    separators = ["\n\n", "\n", ". ", " ", ""]

    def _split_recursive(t: str, seps: list[str]) -> list[str]:
        if len(t) <= chunk_size:
            return [t]
        sep = seps[0]
        rest = seps[1:]
        if sep == "":
            # Base: fixed split
            chunks = []
            start = 0
            while start < len(t):
                end = min(start + chunk_size, len(t))
                chunks.append(t[start:end])
                if end == len(t):
                    break
                start += chunk_size - chunk_overlap
            return chunks

        parts = t.split(sep)
        parts = [p for p in parts if p.strip()]
        result: list[str] = []
        current_parts: list[str] = []
        current_len = 0

        for part in parts:
            part_len = len(part)
            if current_len + part_len + len(sep) > chunk_size and current_parts:
                merged = sep.join(current_parts)
                if len(merged) > chunk_size and rest:
                    result.extend(_split_recursive(merged, rest))
                else:
                    result.append(merged)
                # Keep overlap
                overlap_parts: list[str] = []
                overlap_len = 0
                for p in reversed(current_parts):
                    if overlap_len + len(p) + len(sep) <= chunk_overlap:
                        overlap_parts.insert(0, p)
                        overlap_len += len(p) + len(sep)
                    else:
                        break
                current_parts = overlap_parts
                current_len = overlap_len
            current_parts.append(part)
            current_len += part_len + len(sep)

        if current_parts:
            merged = sep.join(current_parts)
            if len(merged) > chunk_size and rest:
                result.extend(_split_recursive(merged, rest))
            else:
                result.append(merged)

        return result if result else [t]

    raw = _split_recursive(text, separators)
    # Filter micro-fragments
    return [c.strip() for c in raw if len(c.strip()) >= 30]


# ---------------------------------------------------------------------------
# Ingestion Service
# ---------------------------------------------------------------------------


class IngestionService:
    """Stateless service that orchestrates document ingestion.

    All mutable state lives in embedder, vector_store, and retrieval_engine,
    which are injected at call time (not stored on the class).
    """

    def ingest(
        self,
        content: str,
        title: str,
        source: str,
        metadata: dict[str, str],
        chunk_size: int,
        chunk_overlap: int,
        embedder: Any,
        vector_store: Any,
        retrieval_engine: RetrievalEngine,
    ) -> IngestResult:
        """Ingest a document: chunk → embed → store in BM25 + ChromaDB.

        Args:
            content:          Raw text content to index.
            title:            Document title (displayed in citations).
            source:           Source identifier (URL, filename).
            metadata:         Additional key-value metadata.
            chunk_size:       Target chunk size in characters.
            chunk_overlap:    Overlap between consecutive chunks.
            embedder:         Embedding provider (from dependencies).
            vector_store:     ChromaDB vector store (from dependencies).
            retrieval_engine: BM25 + hybrid coordinator (from dependencies).

        Returns:
            IngestResult with indexing statistics.
        """
        t0 = time.monotonic()
        doc_id = _make_doc_id(content, source)

        # Check if already indexed
        if retrieval_engine.document_exists(doc_id):
            logger.info("Document already indexed: %s", doc_id)
            return IngestResult(
                doc_id=doc_id,
                title=title or source,
                source=source,
                chunks_created=0,
                word_count=len(content.split()),
                already_indexed=True,
                indexing_time_ms=(time.monotonic() - t0) * 1000,
            )

        # 1. Chunk
        raw_chunks = _chunk_text(content, chunk_size, chunk_overlap)
        if not raw_chunks:
            raw_chunks = [content]

        total = len(raw_chunks)
        doc_title = title or source or doc_id

        # 2. Build InternalChunk objects for BM25
        internal_chunks: list[InternalChunk] = []
        for idx, chunk_text in enumerate(raw_chunks):
            chunk_id = hashlib.sha256(
                f"{doc_id}:{idx}:{chunk_text[:64]}".encode()
            ).hexdigest()[:16]
            source_name = source.split("/")[-1].split("\\")[-1] or source
            citation = f"{source_name} [chunk {idx+1}/{total}]"
            internal_chunks.append(
                InternalChunk(
                    chunk_id=chunk_id,
                    text=chunk_text,
                    source=source,
                    citation=citation,
                )
            )

        # 3. Embed
        texts = [c.text for c in internal_chunks]
        vectors = embedder.embed_texts(texts)

        # 4. Store in BM25
        doc_info = {
            "title": doc_title,
            "source": source,
            "word_count": len(content.split()),
            "chunk_size": chunk_size,
        }
        retrieval_engine.add_chunks(internal_chunks, doc_id, doc_info)

        # 5. Store in ChromaDB (try to build Chunk objects if P2 is available)
        try:
            self._store_in_chromadb(
                internal_chunks, vectors, doc_id, source, vector_store
            )
        except Exception as exc:
            logger.warning("ChromaDB storage failed (non-fatal): %s", exc)

        elapsed_ms = (time.monotonic() - t0) * 1000
        logger.info(
            "Ingested '%s' → %d chunks in %.0fms",
            doc_title,
            total,
            elapsed_ms,
        )

        return IngestResult(
            doc_id=doc_id,
            title=doc_title,
            source=source,
            chunks_created=total,
            word_count=len(content.split()),
            already_indexed=False,
            indexing_time_ms=elapsed_ms,
        )

    def _store_in_chromadb(
        self,
        internal_chunks: list[InternalChunk],
        vectors: list[list[float]],
        doc_id: str,
        source: str,
        vector_store: Any,
    ) -> None:
        """Store chunks in ChromaDB using the P2 add_chunks interface."""
        # Try the P2 VectorStore interface first
        try:
            from doc_qa.models import Chunk, ChunkMetadata, DocumentType  # type: ignore
            p2_chunks = []
            for ic in internal_chunks:
                meta = ChunkMetadata(
                    source_doc_id=doc_id,
                    source_path=source,
                    document_type=DocumentType.TXT,
                    chunk_index=0,
                    total_chunks=len(internal_chunks),
                    char_start=0,
                    char_end=len(ic.text),
                )
                p2_chunks.append(Chunk(
                    chunk_id=ic.chunk_id,
                    text=ic.text,
                    metadata=meta,
                ))
            vector_store.add_chunks(p2_chunks, vectors)
        except ImportError:
            # Fallback: use minimal add_chunks interface
            vector_store.add_chunks(internal_chunks, vectors)

    def delete_document(
        self,
        doc_id: str,
        retrieval_engine: RetrievalEngine,
        vector_store: Any,
    ) -> int:
        """Remove a document from both BM25 and ChromaDB."""
        # Remove from BM25
        bm25_removed = retrieval_engine.remove_document(doc_id)

        # Remove from ChromaDB
        try:
            chroma_removed = vector_store.delete_document(doc_id)
        except Exception as exc:
            logger.warning("ChromaDB delete failed: %s", exc)
            chroma_removed = 0

        return max(bm25_removed, chroma_removed)


# Singleton service (stateless, safe to share)
ingestion_service = IngestionService()
