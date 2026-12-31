"""
Data models for the Document Q&A RAG pipeline.

All models use Pydantic v2 for validation, serialisation, and clear contracts
between pipeline stages.  Every stage of the pipeline passes typed objects so
that bugs surface at the boundary — not buried inside business logic.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class DocumentType(str, Enum):
    """Supported document types that the loader can ingest."""

    PDF = "pdf"
    TXT = "txt"
    HTML = "html"
    UNKNOWN = "unknown"


class EmbeddingProvider(str, Enum):
    """Embedding provider options.

    MOCK produces deterministic pseudo-embeddings from text hashes — works
    completely offline.  Other providers require API keys.
    """

    MOCK = "mock"
    GEMINI = "gemini"
    OPENAI = "openai"
    SENTENCE_TRANSFORMERS = "sentence_transformers"


class LLMProvider(str, Enum):
    """LLM provider options for answer generation.

    MOCK returns rule-based answers from retrieved context without any API
    calls — suitable for offline testing and CI.
    """

    MOCK = "mock"
    GEMINI = "gemini"
    GROQ = "groq"
    OPENAI = "openai"


class ChunkStrategy(str, Enum):
    """Text chunking strategies."""

    FIXED = "fixed"           # Fixed character count with overlap
    SENTENCE = "sentence"     # Split on sentence boundaries
    PARAGRAPH = "paragraph"   # Split on paragraph boundaries
    RECURSIVE = "recursive"   # LangChain-style recursive character splitter


# ---------------------------------------------------------------------------
# Core data models
# ---------------------------------------------------------------------------


class DocumentMetadata(BaseModel):
    """Metadata preserved from the source document through the whole pipeline."""

    source_path: str = Field(description="Original file path or URL")
    document_type: DocumentType = Field(default=DocumentType.UNKNOWN)
    title: str = Field(default="", description="Document title if extractable")
    author: str = Field(default="", description="Document author if available")
    page_count: int = Field(default=0, ge=0)
    word_count: int = Field(default=0, ge=0)
    file_size_bytes: int = Field(default=0, ge=0)
    loaded_at: datetime = Field(default_factory=datetime.utcnow)
    extra: dict[str, Any] = Field(default_factory=dict)


class Document(BaseModel):
    """A loaded document before chunking.

    Preserves raw text content and all source metadata so we can trace any
    answer back to its original document.
    """

    doc_id: str = Field(description="Unique document identifier (SHA-256 prefix)")
    content: str = Field(description="Full extracted text content")
    metadata: DocumentMetadata

    @field_validator("content")
    @classmethod
    def content_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Document content must not be empty")
        return v

    @property
    def word_count(self) -> int:
        return len(self.content.split())

    def __repr__(self) -> str:
        return (
            f"Document(id={self.doc_id!r}, "
            f"type={self.metadata.document_type}, "
            f"words={self.word_count})"
        )


class ChunkMetadata(BaseModel):
    """Metadata attached to every chunk derived from a Document."""

    source_doc_id: str
    source_path: str
    document_type: DocumentType
    chunk_index: int = Field(ge=0)
    total_chunks: int = Field(ge=1)
    char_start: int = Field(ge=0, description="Character offset in original document")
    char_end: int = Field(ge=0)
    page_hint: int = Field(
        default=0,
        description="Estimated page number (0 = unknown)",
    )
    extra: dict[str, Any] = Field(default_factory=dict)


class Chunk(BaseModel):
    """A text chunk ready for embedding.

    Chunks are the atomic unit of the retrieval index.  Every chunk carries
    enough metadata to reconstruct a full source citation.
    """

    chunk_id: str = Field(description="Unique chunk identifier")
    text: str = Field(description="Chunk text content")
    metadata: ChunkMetadata

    @field_validator("text")
    @classmethod
    def text_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Chunk text must not be empty")
        return v

    @property
    def char_count(self) -> int:
        return len(self.text)

    @property
    def word_count(self) -> int:
        return len(self.text.split())

    def citation(self) -> str:
        """Return a human-readable source citation string."""
        path = Path(self.metadata.source_path).name
        page = f" p.{self.metadata.page_hint}" if self.metadata.page_hint else ""
        return f"{path}{page} [chunk {self.metadata.chunk_index + 1}/{self.metadata.total_chunks}]"

    def __repr__(self) -> str:
        return (
            f"Chunk(id={self.chunk_id!r}, "
            f"chars={self.char_count}, "
            f"src={self.metadata.source_path!r})"
        )


# ---------------------------------------------------------------------------
# Retrieval models
# ---------------------------------------------------------------------------


class SearchResult(BaseModel):
    """A single retrieved chunk with its relevance score.

    Scores are normalised to [0, 1] where 1.0 = most similar.
    For mock embeddings the score is a cosine-like heuristic.
    """

    chunk: Chunk
    score: float = Field(ge=0.0, le=1.0, description="Similarity score [0,1]")
    rank: int = Field(ge=1, description="Rank position in results (1 = best)")

    def __repr__(self) -> str:
        return (
            f"SearchResult(rank={self.rank}, score={self.score:.3f}, "
            f"chunk={self.chunk.chunk_id!r})"
        )


class RetrievalDiagnostics(BaseModel):
    """Diagnostics emitted after a retrieval call.

    Useful for debugging chunking quality, embedding coverage, and score
    distributions without changing any pipeline code.
    """

    query: str
    top_k_requested: int
    results_returned: int
    max_score: float = 0.0
    min_score: float = 0.0
    mean_score: float = 0.0
    collection_name: str = ""
    total_chunks_in_index: int = 0
    retrieval_time_ms: float = 0.0
    embedding_provider: str = ""
    score_distribution: list[float] = Field(default_factory=list)

    def summary(self) -> str:
        return (
            f"Query: {self.query!r}\n"
            f"  Results: {self.results_returned}/{self.top_k_requested}\n"
            f"  Scores: max={self.max_score:.3f} mean={self.mean_score:.3f} "
            f"min={self.min_score:.3f}\n"
            f"  Index size: {self.total_chunks_in_index} chunks\n"
            f"  Time: {self.retrieval_time_ms:.1f}ms"
        )


# ---------------------------------------------------------------------------
# Answer generation models
# ---------------------------------------------------------------------------


class SourcePassage(BaseModel):
    """A displayed source passage that supports an answer.

    Shown below every answer so the user can verify the LLM's claim directly
    against the original text.
    """

    citation: str = Field(description="Human-readable citation string")
    passage: str = Field(description="Verbatim text excerpt used as context")
    score: float = Field(ge=0.0, le=1.0)
    chunk_id: str


class QAResult(BaseModel):
    """The final output of the RAG pipeline for a single question.

    Contains the answer, its source passages, confidence, and metadata about
    how the answer was generated.
    """

    question: str
    answer: str
    source_passages: list[SourcePassage] = Field(default_factory=list)
    answer_found: bool = Field(
        default=True,
        description="False when the pipeline cannot find relevant context",
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Estimated confidence [0,1] based on retrieval scores",
    )
    llm_provider: str = ""
    model_name: str = ""
    generation_time_ms: float = 0.0
    total_pipeline_time_ms: float = 0.0
    diagnostics: RetrievalDiagnostics | None = None

    def display(self) -> str:
        """Return a formatted display string for terminal output."""
        lines = [
            "=" * 60,
            f"Q: {self.question}",
            "=" * 60,
            f"A: {self.answer}",
            "",
        ]
        if self.source_passages:
            lines.append(f"Sources ({len(self.source_passages)}):")
            for i, sp in enumerate(self.source_passages, 1):
                lines.append(f"  [{i}] {sp.citation} (score={sp.score:.3f})")
                excerpt = sp.passage[:200].replace("\n", " ")
                lines.append(f"      \"{excerpt}...\"")
        else:
            lines.append("No source passages found.")
        lines += [
            "",
            f"Confidence: {self.confidence:.2%}  "
            f"Provider: {self.llm_provider}  "
            f"Time: {self.total_pipeline_time_ms:.0f}ms",
            "=" * 60,
        ]
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Pipeline configuration and statistics
# ---------------------------------------------------------------------------


class ChunkingConfig(BaseModel):
    """Configuration for the text chunker.

    These values directly affect retrieval quality — a core tuning parameter
    for any RAG system.
    """

    strategy: ChunkStrategy = ChunkStrategy.RECURSIVE
    chunk_size: int = Field(default=512, ge=50, le=4096)
    chunk_overlap: int = Field(default=64, ge=0, le=512)
    min_chunk_size: int = Field(default=50, ge=10)

    @field_validator("chunk_overlap")
    @classmethod
    def overlap_less_than_size(cls, v: int, info: Any) -> int:
        chunk_size = info.data.get("chunk_size", 512)
        if v >= chunk_size:
            raise ValueError(
                f"chunk_overlap ({v}) must be less than chunk_size ({chunk_size})"
            )
        return v


class IndexingStats(BaseModel):
    """Statistics produced after indexing a batch of documents."""

    documents_indexed: int = 0
    chunks_created: int = 0
    chunks_stored: int = 0
    embeddings_generated: int = 0
    collection_name: str = ""
    indexing_time_ms: float = 0.0
    chunking_config: ChunkingConfig | None = None
    errors: list[str] = Field(default_factory=list)

    def summary(self) -> str:
        return (
            f"Indexed {self.documents_indexed} docs → "
            f"{self.chunks_created} chunks → "
            f"{self.embeddings_generated} embeddings in "
            f"{self.indexing_time_ms:.0f}ms"
        )
