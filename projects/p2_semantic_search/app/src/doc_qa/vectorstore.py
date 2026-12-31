"""
Vector store — ChromaDB-backed persistent storage for chunk embeddings.

Design decisions:
  - Uses ChromaDB in embedded (in-process) mode — no separate server needed.
  - Collections are persisted to disk so the index survives restarts.
  - Each Chunk's metadata is stored alongside the embedding so we can
    reconstruct a full Chunk object from ChromaDB query results.
  - Re-indexing a document that already exists in the collection is handled
    gracefully: existing chunks are deleted first, then re-added.
  - The store is provider-agnostic: it stores raw float vectors from whatever
    Embedder was used.  The only constraint: same provider must be used for
    indexing AND querying (dimensions must match).

ChromaDB distance metrics:
  We use "cosine" distance (1 - cosine_similarity).
  Lower distance = higher similarity.
  We convert to similarity score for display: score = 1 - distance.
"""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Any

from doc_qa.models import (
    Chunk,
    ChunkMetadata,
    DocumentType,
    RetrievalDiagnostics,
    SearchResult,
)

logger = logging.getLogger(__name__)

# Default ChromaDB persist directory
DEFAULT_PERSIST_DIR = ".chroma_db"
DEFAULT_COLLECTION = "doc_qa_chunks"


# ---------------------------------------------------------------------------
# Metadata serialisation helpers
# ---------------------------------------------------------------------------


def _chunk_meta_to_chroma(chunk: Chunk) -> dict[str, Any]:
    """Flatten ChunkMetadata into a ChromaDB-compatible flat dict.

    ChromaDB metadata values must be str, int, float, or bool — no nested
    dicts or lists.  We serialise complex fields to JSON strings.
    """
    m = chunk.metadata
    return {
        "chunk_id": chunk.chunk_id,
        "source_doc_id": m.source_doc_id,
        "source_path": m.source_path,
        "document_type": m.document_type.value,
        "chunk_index": m.chunk_index,
        "total_chunks": m.total_chunks,
        "char_start": m.char_start,
        "char_end": m.char_end,
        "page_hint": m.page_hint,
        "extra": json.dumps(m.extra),
    }


def _chroma_to_chunk(doc_id: str, text: str, meta: dict[str, Any]) -> Chunk:
    """Reconstruct a Chunk from ChromaDB result fields."""
    extra = {}
    try:
        extra = json.loads(meta.get("extra", "{}"))
    except (json.JSONDecodeError, TypeError):
        pass

    chunk_meta = ChunkMetadata(
        source_doc_id=meta.get("source_doc_id", ""),
        source_path=meta.get("source_path", ""),
        document_type=DocumentType(meta.get("document_type", "unknown")),
        chunk_index=int(meta.get("chunk_index", 0)),
        total_chunks=int(meta.get("total_chunks", 1)),
        char_start=int(meta.get("char_start", 0)),
        char_end=int(meta.get("char_end", 0)),
        page_hint=int(meta.get("page_hint", 0)),
        extra=extra,
    )
    return Chunk(
        chunk_id=meta.get("chunk_id", doc_id),
        text=text,
        metadata=chunk_meta,
    )


# ---------------------------------------------------------------------------
# VectorStore class
# ---------------------------------------------------------------------------


class VectorStore:
    """ChromaDB-backed persistent vector store for document chunks.

    Usage:
        store = VectorStore(persist_dir=".chroma_db")
        store.add_chunks(chunks, vectors)
        results = store.search(query_vector, top_k=5)
    """

    def __init__(
        self,
        persist_dir: str | Path = DEFAULT_PERSIST_DIR,
        collection_name: str = DEFAULT_COLLECTION,
    ) -> None:
        self.persist_dir = str(persist_dir)
        self.collection_name = collection_name
        self._client: Any = None
        self._collection: Any = None
        self._initialised = False

    def _ensure_init(self) -> None:
        """Lazy initialisation — connect to ChromaDB on first use."""
        if self._initialised:
            return
        try:
            import chromadb  # type: ignore
            from chromadb.config import Settings  # type: ignore

            self._client = chromadb.PersistentClient(
                path=self.persist_dir,
                settings=Settings(anonymized_telemetry=False),
            )
            self._collection = self._client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"},
            )
            self._initialised = True
            logger.info(
                "ChromaDB collection '%s' ready at '%s' (%d chunks)",
                self.collection_name,
                self.persist_dir,
                self._collection.count(),
            )
        except ImportError:
            raise ImportError(
                "chromadb is not installed. Run: pip install chromadb"
            )

    # ------------------------------------------------------------------
    # Write operations
    # ------------------------------------------------------------------

    def add_chunks(
        self,
        chunks: list[Chunk],
        vectors: list[list[float]],
        overwrite_doc_ids: list[str] | None = None,
    ) -> int:
        """Add chunks and their embeddings to the collection.

        Args:
            chunks:           Chunk objects to store.
            vectors:          Corresponding embedding vectors (same order).
            overwrite_doc_ids: If set, delete existing chunks for these doc_ids
                              before adding.  Used for document reindexing.

        Returns:
            Number of chunks successfully added.
        """
        self._ensure_init()

        if len(chunks) != len(vectors):
            raise ValueError(
                f"chunks ({len(chunks)}) and vectors ({len(vectors)}) must match"
            )

        if not chunks:
            return 0

        # Delete existing chunks for reindexing
        if overwrite_doc_ids:
            for doc_id in overwrite_doc_ids:
                self.delete_document(doc_id)

        ids = [c.chunk_id for c in chunks]
        documents = [c.text for c in chunks]
        embeddings = [v for v in vectors]
        metadatas = [_chunk_meta_to_chroma(c) for c in chunks]

        # ChromaDB upsert handles duplicates gracefully
        self._collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

        logger.info(
            "Added %d chunks to collection '%s'",
            len(chunks),
            self.collection_name,
        )
        return len(chunks)

    def delete_document(self, doc_id: str) -> int:
        """Delete all chunks belonging to a document.

        Returns number of deleted chunks.
        """
        self._ensure_init()
        try:
            existing = self._collection.get(
                where={"source_doc_id": doc_id},
                include=["metadatas"],
            )
            ids_to_delete = existing["ids"]
            if ids_to_delete:
                self._collection.delete(ids=ids_to_delete)
                logger.info(
                    "Deleted %d chunks for doc_id='%s'",
                    len(ids_to_delete),
                    doc_id,
                )
                return len(ids_to_delete)
        except Exception as exc:
            logger.warning("Error deleting doc %s: %s", doc_id, exc)
        return 0

    def clear(self) -> None:
        """Delete all chunks from the collection."""
        self._ensure_init()
        self._client.delete_collection(self.collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("Cleared collection '%s'", self.collection_name)

    # ------------------------------------------------------------------
    # Read operations
    # ------------------------------------------------------------------

    def search(
        self,
        query_vector: list[float],
        top_k: int = 5,
        where_filter: dict[str, Any] | None = None,
    ) -> tuple[list[SearchResult], RetrievalDiagnostics]:
        """Semantic search: find the top-k most similar chunks.

        Args:
            query_vector:  Embedded query vector.
            top_k:         Number of results to return.
            where_filter:  Optional ChromaDB metadata filter.

        Returns:
            Tuple of (results, diagnostics).
        """
        self._ensure_init()
        t0 = time.monotonic()

        total_in_index = self._collection.count()
        effective_k = min(top_k, total_in_index)

        if effective_k == 0:
            diag = RetrievalDiagnostics(
                query="",
                top_k_requested=top_k,
                results_returned=0,
                total_chunks_in_index=0,
                collection_name=self.collection_name,
                retrieval_time_ms=0.0,
            )
            return [], diag

        query_kwargs: dict[str, Any] = {
            "query_embeddings": [query_vector],
            "n_results": effective_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if where_filter:
            query_kwargs["where"] = where_filter

        raw = self._collection.query(**query_kwargs)

        elapsed_ms = (time.monotonic() - t0) * 1000

        ids = raw["ids"][0]
        docs = raw["documents"][0]
        metas = raw["metadatas"][0]
        distances = raw["distances"][0]

        results: list[SearchResult] = []
        scores: list[float] = []

        for rank, (doc_id, text, meta, dist) in enumerate(
            zip(ids, docs, metas, distances), start=1
        ):
            # ChromaDB cosine distance = 1 - cosine_similarity
            score = max(0.0, min(1.0, 1.0 - dist))
            scores.append(score)

            chunk = _chroma_to_chunk(doc_id, text, meta)
            results.append(SearchResult(chunk=chunk, score=score, rank=rank))

        diag = RetrievalDiagnostics(
            query="",  # filled in by retriever
            top_k_requested=top_k,
            results_returned=len(results),
            max_score=max(scores) if scores else 0.0,
            min_score=min(scores) if scores else 0.0,
            mean_score=sum(scores) / len(scores) if scores else 0.0,
            collection_name=self.collection_name,
            total_chunks_in_index=total_in_index,
            retrieval_time_ms=elapsed_ms,
            score_distribution=scores,
        )

        logger.debug(
            "Search returned %d results in %.0fms (top score=%.3f)",
            len(results),
            elapsed_ms,
            diag.max_score,
        )
        return results, diag

    def count(self) -> int:
        """Return total number of chunks in the collection."""
        self._ensure_init()
        return self._collection.count()

    def list_sources(self) -> list[str]:
        """Return unique source file paths in the collection."""
        self._ensure_init()
        try:
            all_meta = self._collection.get(include=["metadatas"])
            paths = {m.get("source_path", "") for m in all_meta["metadatas"]}
            return sorted(p for p in paths if p)
        except Exception as exc:
            logger.warning("Could not list sources: %s", exc)
            return []

    def document_exists(self, doc_id: str) -> bool:
        """Check if any chunks for a given doc_id exist in the collection."""
        self._ensure_init()
        try:
            result = self._collection.get(
                where={"source_doc_id": doc_id},
                limit=1,
                include=["metadatas"],
            )
            return len(result["ids"]) > 0
        except Exception:
            return False

    def __repr__(self) -> str:
        count = self._collection.count() if self._initialised else "?"
        return (
            f"VectorStore(collection={self.collection_name!r}, "
            f"dir={self.persist_dir!r}, chunks={count})"
        )
