"""
RAG Pipeline for the Production AI Engineering Platform.

Integrates: document ingestion, text chunking, embedding, vector storage,
retrieval (BM25 + semantic), and answer generation.

All providers have MOCK implementations that work offline.
"""

from __future__ import annotations

import hashlib
import logging
import math
import re
import time
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Internal chunk representation
# ---------------------------------------------------------------------------


@dataclass
class Chunk:
    chunk_id: str
    text: str
    source: str
    citation: str
    tokens: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Text chunker
# ---------------------------------------------------------------------------


def chunk_text(text: str, chunk_size: int = 512, chunk_overlap: int = 64) -> list[str]:
    """Recursive character splitter."""
    separators = ["\n\n", "\n", ". ", " ", ""]

    def _split(t: str, seps: list[str]) -> list[str]:
        if len(t) <= chunk_size:
            return [t]
        sep = seps[0]
        rest = seps[1:]
        if sep == "":
            chunks = []
            start = 0
            while start < len(t):
                end = min(start + chunk_size, len(t))
                chunks.append(t[start:end])
                if end == len(t):
                    break
                start += chunk_size - chunk_overlap
            return chunks

        parts = [p for p in t.split(sep) if p.strip()]
        result: list[str] = []
        cur: list[str] = []
        cur_len = 0

        for part in parts:
            if cur_len + len(part) > chunk_size and cur:
                merged = sep.join(cur)
                result.extend(_split(merged, rest) if len(merged) > chunk_size else [merged])
                overlap: list[str] = []
                olen = 0
                for p in reversed(cur):
                    if olen + len(p) <= chunk_overlap:
                        overlap.insert(0, p)
                        olen += len(p)
                    else:
                        break
                cur = overlap
                cur_len = olen
            cur.append(part)
            cur_len += len(part)

        if cur:
            merged = sep.join(cur)
            result.extend(_split(merged, rest) if len(merged) > chunk_size else [merged])
        return result if result else [t]

    raw = _split(text, separators)
    return [c.strip() for c in raw if len(c.strip()) >= 30]


# ---------------------------------------------------------------------------
# MOCK Embedder
# ---------------------------------------------------------------------------


class MockEmbedder:
    """Deterministic hash-based embedder for offline use."""

    DIM = 384

    def embed(self, text: str) -> list[float]:
        vec = [0.0] * self.DIM
        h = hashlib.md5(text.encode()).digest()
        for i in range(min(16, self.DIM)):
            vec[i] = (h[i] - 128) / 256.0
        tokens = re.findall(r"[a-z]+", text.lower())
        if tokens:
            counts = Counter(tokens)
            total = len(tokens)
            for word, freq in counts.items():
                tf = freq / total
                slot = int(hashlib.md5(word.encode()).hexdigest(), 16) % self.DIM
                vec[slot] += tf
        mag = math.sqrt(sum(x * x for x in vec))
        if mag > 1e-10:
            vec = [x / mag for x in vec]
        return vec

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed(t) for t in texts]


# ---------------------------------------------------------------------------
# In-memory Vector Store
# ---------------------------------------------------------------------------


class MockVectorStore:
    """In-memory vector store with cosine similarity search."""

    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._vectors: list[list[float]] = []

    def add(self, chunks: list[Chunk], vectors: list[list[float]]) -> None:
        self._chunks.extend(chunks)
        self._vectors.extend(vectors)

    def search(self, query_vec: list[float], top_k: int = 5) -> list[tuple[Chunk, float]]:
        if not self._chunks:
            return []
        scores = []
        for i, vec in enumerate(self._vectors):
            dot = sum(a * b for a, b in zip(query_vec, vec))
            scores.append((i, max(0.0, min(1.0, dot))))
        scores.sort(key=lambda x: x[1], reverse=True)
        return [(self._chunks[i], s) for i, s in scores[:top_k]]

    def delete(self, chunk_ids: set[str]) -> int:
        before = len(self._chunks)
        pairs = [(c, v) for c, v in zip(self._chunks, self._vectors) if c.chunk_id not in chunk_ids]
        self._chunks = [c for c, _ in pairs]
        self._vectors = [v for _, v in pairs]
        return before - len(self._chunks)

    def count(self) -> int:
        return len(self._chunks)


# ---------------------------------------------------------------------------
# BM25 Index
# ---------------------------------------------------------------------------


def _tokenise(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class BM25Index:
    K1 = 1.5
    B = 0.75

    def __init__(self) -> None:
        self._chunks: list[Chunk] = []
        self._df: Counter = Counter()
        self._avgdl = 0.0
        self._n = 0

    def add(self, chunk: Chunk) -> None:
        if not chunk.tokens:
            chunk.tokens = _tokenise(chunk.text)
        self._chunks.append(chunk)
        self._n += 1
        for term in set(chunk.tokens):
            self._df[term] += 1
        self._avgdl = sum(len(c.tokens) for c in self._chunks) / self._n

    def search(self, query: str, top_k: int = 10) -> list[tuple[Chunk, float]]:
        if not self._chunks:
            return []
        qtokens = _tokenise(query)
        if not qtokens:
            return []
        scores: dict[int, float] = {}
        for term in qtokens:
            df = self._df.get(term, 0)
            if df == 0:
                continue
            idf = math.log((self._n - df + 0.5) / (df + 0.5) + 1)
            for idx, chunk in enumerate(self._chunks):
                if not chunk.text:
                    continue
                tf = chunk.tokens.count(term)
                if tf == 0:
                    continue
                dl = len(chunk.tokens)
                denom = tf + self.K1 * (1 - self.B + self.B * dl / max(1, self._avgdl))
                scores[idx] = scores.get(idx, 0.0) + idf * (tf * (self.K1 + 1)) / denom

        if not scores:
            return []
        max_s = max(scores.values())
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
        return [(self._chunks[i], s / max_s) for i, s in ranked if self._chunks[i].text]

    @property
    def size(self) -> int:
        return self._n


# ---------------------------------------------------------------------------
# RRF fusion
# ---------------------------------------------------------------------------


def rrf_fuse(
    sem: list[tuple[Chunk, float]],
    bm25: list[tuple[Chunk, float]],
    sem_weight: float = 0.6,
    k: int = 60,
) -> list[tuple[Chunk, float]]:
    bm25_weight = 1.0 - sem_weight
    scores: dict[str, float] = {}
    lookup: dict[str, Chunk] = {}
    for rank, (chunk, _) in enumerate(sem, 1):
        scores[chunk.chunk_id] = scores.get(chunk.chunk_id, 0.0) + sem_weight / (k + rank)
        lookup[chunk.chunk_id] = chunk
    for rank, (chunk, _) in enumerate(bm25, 1):
        scores[chunk.chunk_id] = scores.get(chunk.chunk_id, 0.0) + bm25_weight / (k + rank)
        lookup[chunk.chunk_id] = chunk
    max_s = max(scores.values()) if scores else 1.0
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return [(lookup[cid], s / max_s) for cid, s in ranked]


# ---------------------------------------------------------------------------
# Mock LLM Generator
# ---------------------------------------------------------------------------


def mock_generate(question: str, chunks: list[tuple[Chunk, float]]) -> str:
    if not chunks or chunks[0][1] < 0.05:
        return (
            "[OFFLINE MOCK] No relevant information found. "
            "Ingest documents first or rephrase the question."
        )
    stop = {"what", "is", "are", "how", "does", "do", "the", "a", "an", "in", "of",
            "to", "and", "or", "for", "with", "that", "this", "it", "its"}
    keywords = {w.lower() for w in re.findall(r"[a-z]+", question.lower())
                if w not in stop and len(w) > 2}

    best: list[str] = []
    for chunk, _ in chunks[:3]:
        sentences = re.split(r"(?<=[.!?])\s+", chunk.text)
        for sent in sentences:
            sent_words = set(re.findall(r"[a-z]+", sent.lower()))
            if len(keywords & sent_words) >= min(2, len(keywords)):
                best.append(sent.strip())

    if best:
        return f"[OFFLINE MOCK] Based on indexed documents: {' '.join(best[:3])}"
    return f"[OFFLINE MOCK] From the most relevant passage: {chunks[0][0].text[:400].strip()}"


# ---------------------------------------------------------------------------
# RAG Pipeline (the main service)
# ---------------------------------------------------------------------------


class RAGPipeline:
    """Production RAG pipeline integrating all retrieval components."""

    def __init__(self) -> None:
        self._embedder = MockEmbedder()
        self._vector_store = MockVectorStore()
        self._bm25 = BM25Index()
        self._doc_registry: dict[str, dict[str, Any]] = {}
        self._chunk_registry: dict[str, list[str]] = {}
        logger.info("RAGPipeline initialised (MOCK providers)")

    # -- Ingestion ---

    def _make_doc_id(self, content: str, source: str) -> str:
        combined = f"{source}::{content[:256]}"
        return hashlib.sha256(combined.encode()).hexdigest()[:12]

    def ingest(
        self,
        content: str,
        title: str,
        source: str,
        metadata: dict[str, str],
        chunk_size: int = 512,
        chunk_overlap: int = 64,
    ) -> dict[str, Any]:
        t0 = time.monotonic()
        doc_id = self._make_doc_id(content, source)

        if doc_id in self._doc_registry:
            return {
                "doc_id": doc_id, "title": title or source, "source": source,
                "chunks_created": 0, "word_count": len(content.split()),
                "already_indexed": True, "indexing_time_ms": 0.0,
            }

        raw_chunks = chunk_text(content, chunk_size, chunk_overlap) or [content]
        total = len(raw_chunks)
        source_name = source.split("/")[-1].split("\\")[-1] or source
        doc_title = title or source_name or doc_id

        chunks: list[Chunk] = []
        for idx, ctext in enumerate(raw_chunks):
            cid = hashlib.sha256(f"{doc_id}:{idx}:{ctext[:64]}".encode()).hexdigest()[:16]
            chunks.append(Chunk(
                chunk_id=cid,
                text=ctext,
                source=source,
                citation=f"{source_name} [chunk {idx+1}/{total}]",
            ))

        # Embed + store in vector store
        vectors = self._embedder.embed_batch([c.text for c in chunks])
        self._vector_store.add(chunks, vectors)

        # Store in BM25
        for chunk in chunks:
            self._bm25.add(chunk)

        # Registry
        self._chunk_registry[doc_id] = [c.chunk_id for c in chunks]
        self._doc_registry[doc_id] = {"title": doc_title, "source": source}

        elapsed_ms = (time.monotonic() - t0) * 1000
        logger.info("Ingested '%s' → %d chunks in %.0fms", doc_title, total, elapsed_ms)
        return {
            "doc_id": doc_id, "title": doc_title, "source": source,
            "chunks_created": total, "word_count": len(content.split()),
            "already_indexed": False, "indexing_time_ms": elapsed_ms,
        }

    def delete_document(self, doc_id: str) -> int:
        chunk_ids = set(self._chunk_registry.pop(doc_id, []))
        self._doc_registry.pop(doc_id, None)
        return self._vector_store.delete(chunk_ids)

    def document_exists(self, doc_id: str) -> bool:
        return doc_id in self._doc_registry

    def list_documents(self) -> list[dict[str, Any]]:
        return [
            {"doc_id": did, "chunk_count": len(cids), **self._doc_registry.get(did, {})}
            for did, cids in self._chunk_registry.items()
        ]

    # -- Retrieval ---

    def search(
        self,
        query: str,
        mode: str = "hybrid",
        top_k: int = 5,
        source_filter: str | None = None,
        sem_weight: float = 0.6,
    ) -> list[tuple[Chunk, float]]:
        if mode == "bm25":
            results = self._bm25.search(query, top_k=top_k * 2)
        elif mode == "semantic":
            q_vec = self._embedder.embed(query)
            sr = self._vector_store.search(q_vec, top_k=top_k * 2)
            results = [(c, s) for c, s in sr]
        else:  # hybrid
            q_vec = self._embedder.embed(query)
            sem = [(c, s) for c, s in self._vector_store.search(q_vec, top_k=top_k * 2)]
            bm = self._bm25.search(query, top_k=top_k * 2)
            results = rrf_fuse(sem, bm, sem_weight=sem_weight)

        if source_filter:
            results = [(c, s) for c, s in results if source_filter in c.source]

        return results[:top_k]

    def ask(self, question: str, mode: str = "hybrid", top_k: int = 5) -> dict[str, Any]:
        t0 = time.monotonic()
        chunks = self.search(question, mode=mode, top_k=top_k)
        answer = mock_generate(question, chunks)
        answer_found = bool(chunks) and chunks[0][1] >= 0.05
        confidence = sum(s for _, s in chunks[:3]) / 3 if chunks[:3] else 0.0
        return {
            "answer": answer, "answer_found": answer_found,
            "confidence": min(1.0, round(confidence, 4)),
            "chunks": chunks, "total_time_ms": (time.monotonic() - t0) * 1000,
        }

    @property
    def index_size(self) -> int:
        return self._bm25.size
