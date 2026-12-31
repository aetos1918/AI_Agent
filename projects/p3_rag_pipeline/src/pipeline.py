"""
Project 3: Production RAG Pipeline
AI Engineering Masterclass - Vol 3 Capstone

Reference implementation of a complete RAG pipeline.
"""
from __future__ import annotations

import asyncio
import hashlib
import re
from dataclasses import dataclass, field
from typing import Optional


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class Document:
    """A single document chunk ready for indexing."""
    content: str
    metadata: dict = field(default_factory=dict)

    @property
    def doc_id(self) -> str:
        """Deterministic ID based on content hash."""
        return hashlib.sha256(self.content.encode()).hexdigest()[:16]


@dataclass
class RetrievedChunk:
    """A chunk returned from retrieval with its score."""
    doc_id: str
    content: str
    metadata: dict
    score: float


@dataclass
class RAGResult:
    """Final answer with supporting sources."""
    question: str
    answer: str
    sources: list[RetrievedChunk]
    faithfulness_score: Optional[float] = None


# ---------------------------------------------------------------------------
# Chunker
# ---------------------------------------------------------------------------

class RecursiveTextSplitter:
    """Split text into overlapping chunks respecting sentence boundaries."""

    SEPARATORS = ["\n\n", "\n", ". ", "! ", "? ", " ", ""]

    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 64):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split(self, text: str, metadata: dict = None) -> list[Document]:
        """Split text into Document chunks."""
        metadata = metadata or {}
        chunks = self._recursive_split(text, self.SEPARATORS)
        docs = []
        for i, chunk in enumerate(chunks):
            if chunk.strip():
                docs.append(Document(
                    content=chunk.strip(),
                    metadata={**metadata, "chunk_index": i, "total_chunks": len(chunks)}
                ))
        return docs

    def _recursive_split(self, text: str, separators: list[str]) -> list[str]:
        """Recursively split using the first separator that produces chunks < chunk_size."""
        if not text:
            return []

        sep = separators[0] if separators else ""
        splits = text.split(sep) if sep else list(text)

        chunks = []
        current = ""
        for s in splits:
            piece = s + sep if sep and not s.endswith(sep) else s
            if len(current) + len(piece) <= self.chunk_size:
                current += piece
            else:
                if current:
                    chunks.append(current)
                    # Keep overlap
                    overlap_start = max(0, len(current) - self.chunk_overlap)
                    current = current[overlap_start:] + piece
                else:
                    # Piece itself is too big — recurse with smaller separator
                    if len(separators) > 1:
                        sub = self._recursive_split(piece, separators[1:])
                        chunks.extend(sub[:-1])
                        current = sub[-1] if sub else ""
                    else:
                        chunks.append(piece)
                        current = ""
        if current:
            chunks.append(current)
        return chunks


# ---------------------------------------------------------------------------
# Embedder (CPU-compatible, uses numpy cosine similarity as stand-in)
# ---------------------------------------------------------------------------

class MockEmbedder:
    """
    CPU-only mock embedder for exercises without an OpenAI key.
    Uses TF-IDF-inspired sparse vectors for similarity testing.
    Replace with OpenAI/local model for real use.
    """

    def __init__(self, dimensions: int = 128):
        self.dimensions = dimensions
        self._vocab: dict[str, int] = {}

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r'\b\w+\b', text.lower())

    def _get_or_add(self, token: str) -> int:
        if token not in self._vocab:
            self._vocab[token] = len(self._vocab) % self.dimensions
        return self._vocab[token]

    def embed(self, text: str) -> list[float]:
        """Return a normalized sparse-ish vector."""
        import math
        tokens = self._tokenize(text)
        vec = [0.0] * self.dimensions
        for token in tokens:
            idx = self._get_or_add(token)
            vec[idx] += 1.0
        # L2 normalize
        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec

    async def embed_async(self, text: str) -> list[float]:
        return self.embed(text)

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Simulate batch embedding."""
        await asyncio.sleep(0)  # yield to event loop
        return [self.embed(t) for t in texts]


# ---------------------------------------------------------------------------
# In-memory Vector Store
# ---------------------------------------------------------------------------

class InMemoryVectorStore:
    """Simple in-memory vector store with cosine similarity search."""

    def __init__(self):
        self._store: list[tuple[list[float], RetrievedChunk]] = []

    def add(self, embedding: list[float], chunk: RetrievedChunk) -> None:
        self._store.append((embedding, chunk))

    def search(self, query_embedding: list[float], k: int = 10) -> list[RetrievedChunk]:
        """Return top-k chunks by cosine similarity."""
        import math

        def cosine_sim(a: list[float], b: list[float]) -> float:
            dot = sum(x * y for x, y in zip(a, b))
            norm_a = math.sqrt(sum(x * x for x in a))
            norm_b = math.sqrt(sum(x * x for x in b))
            if norm_a == 0 or norm_b == 0:
                return 0.0
            return dot / (norm_a * norm_b)

        scored = [(cosine_sim(query_embedding, emb), chunk)
                  for emb, chunk in self._store]
        scored.sort(key=lambda x: x[0], reverse=True)
        results = []
        for score, chunk in scored[:k]:
            results.append(RetrievedChunk(
                doc_id=chunk.doc_id,
                content=chunk.content,
                metadata=chunk.metadata,
                score=score
            ))
        return results

    def __len__(self) -> int:
        return len(self._store)


# ---------------------------------------------------------------------------
# BM25 Sparse Retriever
# ---------------------------------------------------------------------------

class BM25Retriever:
    """Simple BM25 implementation for sparse keyword retrieval."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self._docs: list[RetrievedChunk] = []
        self._tf: list[dict[str, float]] = []
        self._df: dict[str, int] = {}
        self._avgdl: float = 0.0

    def _tokenize(self, text: str) -> list[str]:
        return re.findall(r'\b\w+\b', text.lower())

    def add_documents(self, chunks: list[RetrievedChunk]) -> None:
        import math
        self._docs = chunks
        self._tf = []
        self._df = {}

        all_lens = []
        for chunk in chunks:
            tokens = self._tokenize(chunk.content)
            all_lens.append(len(tokens))
            tf: dict[str, float] = {}
            for tok in tokens:
                tf[tok] = tf.get(tok, 0) + 1
            self._tf.append(tf)
            for tok in set(tokens):
                self._df[tok] = self._df.get(tok, 0) + 1

        self._avgdl = sum(all_lens) / len(all_lens) if all_lens else 1.0
        N = len(chunks)
        self._idf: dict[str, float] = {
            tok: math.log((N - df + 0.5) / (df + 0.5) + 1)
            for tok, df in self._df.items()
        }

    def search(self, query: str, k: int = 10) -> list[RetrievedChunk]:
        query_tokens = self._tokenize(query)
        scores = []
        for i, (tf, chunk) in enumerate(zip(self._tf, self._docs)):
            dl = sum(tf.values())
            score = 0.0
            for tok in query_tokens:
                if tok in tf:
                    idf = self._idf.get(tok, 0)
                    tf_val = tf[tok]
                    score += idf * (tf_val * (self.k1 + 1)) / (
                        tf_val + self.k1 * (1 - self.b + self.b * dl / self._avgdl)
                    )
            scores.append((score, chunk))

        scores.sort(key=lambda x: x[0], reverse=True)
        return [
            RetrievedChunk(
                doc_id=chunk.doc_id,
                content=chunk.content,
                metadata=chunk.metadata,
                score=score
            )
            for score, chunk in scores[:k]
        ]


# ---------------------------------------------------------------------------
# Reciprocal Rank Fusion
# ---------------------------------------------------------------------------

def reciprocal_rank_fusion(
    rankings: list[list[RetrievedChunk]], k: int = 60
) -> list[RetrievedChunk]:
    """Merge multiple ranked lists using RRF."""
    scores: dict[str, float] = {}
    chunks_by_id: dict[str, RetrievedChunk] = {}

    for ranked_list in rankings:
        for rank, chunk in enumerate(ranked_list):
            doc_id = chunk.doc_id
            scores[doc_id] = scores.get(doc_id, 0) + 1.0 / (k + rank + 1)
            chunks_by_id[doc_id] = chunk

    sorted_ids = sorted(scores, key=lambda x: scores[x], reverse=True)
    result = []
    for doc_id in sorted_ids:
        chunk = chunks_by_id[doc_id]
        result.append(RetrievedChunk(
            doc_id=doc_id,
            content=chunk.content,
            metadata=chunk.metadata,
            score=scores[doc_id]
        ))
    return result


# ---------------------------------------------------------------------------
# Generator (mock for CPU-only exercises)
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a precise assistant. Use ONLY the provided context to answer questions.
When you use information, cite it as [1], [2], etc.
If the context does not contain the answer, respond: "I don't have that information in the provided context."
"""


class MockGenerator:
    """
    CPU-only mock generator for exercises without an LLM API key.
    Returns a template answer. Replace with OpenAI/local LLM for real use.
    """

    async def generate(
        self, question: str, chunks: list[RetrievedChunk]
    ) -> str:
        if not chunks:
            return "I don't have that information in the provided context."

        context_parts = []
        for i, chunk in enumerate(chunks, 1):
            context_parts.append(f"[{i}] {chunk.content[:200]}...")

        context = "\n".join(context_parts)
        # Mock answer - in production, call LLM API here
        answer = (
            f"Based on the provided context, here is the answer to '{question}':\n\n"
            f"The relevant information comes from [1]"
        )
        if len(chunks) > 1:
            answer += f" and [2]"
        answer += ". (Replace MockGenerator with real LLM for actual answers.)"
        return answer


# ---------------------------------------------------------------------------
# Main RAG Pipeline
# ---------------------------------------------------------------------------

class RAGPipeline:
    """
    End-to-end RAG pipeline combining:
    - Chunking
    - Embedding (async batch)
    - Hybrid retrieval (dense + BM25 + RRF)
    - Answer generation with citations
    """

    def __init__(
        self,
        embedder: MockEmbedder = None,
        vector_store: InMemoryVectorStore = None,
        bm25: BM25Retriever = None,
        generator: MockGenerator = None,
        top_k_retrieve: int = 20,
        top_k_final: int = 5,
    ):
        self.embedder = embedder or MockEmbedder()
        self.vector_store = vector_store or InMemoryVectorStore()
        self.bm25 = bm25 or BM25Retriever()
        self.generator = generator or MockGenerator()
        self.top_k_retrieve = top_k_retrieve
        self.top_k_final = top_k_final
        self._all_chunks: list[RetrievedChunk] = []

    async def index(self, documents: list[Document]) -> int:
        """
        Offline pipeline: embed and store all document chunks.
        Returns number of chunks indexed.
        """
        if not documents:
            return 0

        # Batch embed all documents
        texts = [doc.content for doc in documents]
        embeddings = await self.embedder.embed_batch(texts)

        for doc, emb in zip(documents, embeddings):
            chunk = RetrievedChunk(
                doc_id=doc.doc_id,
                content=doc.content,
                metadata=doc.metadata,
                score=0.0
            )
            self.vector_store.add(emb, chunk)
            self._all_chunks.append(chunk)

        # Build BM25 index
        self.bm25.add_documents(self._all_chunks)
        return len(documents)

    async def query(self, question: str) -> RAGResult:
        """
        Online pipeline: retrieve relevant chunks and generate answer.
        """
        if len(self.vector_store) == 0:
            return RAGResult(
                question=question,
                answer="No documents have been indexed. Please call index() first.",
                sources=[]
            )

        # 1. Embed query
        query_embedding = await self.embedder.embed_async(question)

        # 2. Dense retrieval
        dense_results = self.vector_store.search(query_embedding, k=self.top_k_retrieve)

        # 3. Sparse retrieval (BM25)
        sparse_results = self.bm25.search(question, k=self.top_k_retrieve)

        # 4. Hybrid fusion with RRF
        fused = reciprocal_rank_fusion([dense_results, sparse_results])
        top_chunks = fused[:self.top_k_final]

        # 5. Generate answer
        answer = await self.generator.generate(question, top_chunks)

        return RAGResult(
            question=question,
            answer=answer,
            sources=top_chunks
        )


# ---------------------------------------------------------------------------
# Convenience: build pipeline from text
# ---------------------------------------------------------------------------

async def build_pipeline_from_text(text: str, **kwargs) -> RAGPipeline:
    """Create and index a RAG pipeline from raw text."""
    splitter = RecursiveTextSplitter(chunk_size=512, chunk_overlap=64)
    documents = splitter.split(text, metadata={"source": "inline"})
    pipeline = RAGPipeline(**kwargs)
    n = await pipeline.index(documents)
    print(f"Indexed {n} chunks.")
    return pipeline
