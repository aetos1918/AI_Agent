"""
Pydantic models for the Knowledge Base API.

All request/response bodies use Pydantic v2 for:
  - Automatic validation and informative error messages
  - OpenAPI schema generation (FastAPI uses these for /docs)
  - Type safety throughout the application

Design: separate Request/Response models per endpoint.
Never return internal models (like Chunk) directly —
convert to response models at the router boundary.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class RetrievalMode(str, Enum):
    """Retrieval strategy selection."""
    SEMANTIC = "semantic"    # Dense vector cosine similarity
    BM25 = "bm25"            # Sparse keyword TF-IDF/BM25
    HYBRID = "hybrid"        # RRF fusion of semantic + BM25


class LLMProvider(str, Enum):
    """LLM provider for answer generation."""
    MOCK = "mock"
    GEMINI = "gemini"
    GROQ = "groq"
    OPENAI = "openai"


# ---------------------------------------------------------------------------
# Document models
# ---------------------------------------------------------------------------


class DocumentIngestRequest(BaseModel):
    """Request body for POST /documents/ingest"""

    content: str = Field(
        min_length=10,
        description="Text content to index (minimum 10 characters)",
    )
    title: str = Field(
        default="",
        max_length=200,
        description="Document title (optional)",
    )
    source: str = Field(
        default="api_upload",
        max_length=200,
        description="Source identifier (URL, filename, etc.)",
    )
    metadata: dict[str, str] = Field(
        default_factory=dict,
        description="Optional key-value metadata to store with the document",
    )
    chunk_size: int = Field(
        default=512,
        ge=50,
        le=4096,
        description="Chunk size in characters",
    )
    chunk_overlap: int = Field(
        default=64,
        ge=0,
        le=512,
        description="Overlap between consecutive chunks",
    )

    @field_validator("chunk_overlap")
    @classmethod
    def overlap_less_than_size(cls, v: int, info: Any) -> int:
        chunk_size = info.data.get("chunk_size", 512)
        if v >= chunk_size:
            raise ValueError(
                f"chunk_overlap ({v}) must be less than chunk_size ({chunk_size})"
            )
        return v


class DocumentIngestResponse(BaseModel):
    """Response for POST /documents/ingest"""

    doc_id: str = Field(description="Unique document identifier (SHA-256 prefix)")
    title: str
    source: str
    chunks_created: int
    word_count: int
    already_indexed: bool = Field(
        default=False,
        description="True if the document was already in the index",
    )
    indexing_time_ms: float


class DocumentInfo(BaseModel):
    """Summary of a single indexed document."""

    doc_id: str
    title: str
    source: str
    chunk_count: int
    indexed_at: str = ""


class DocumentListResponse(BaseModel):
    """Response for GET /documents"""

    documents: list[DocumentInfo]
    total: int


class DocumentDeleteResponse(BaseModel):
    """Response for DELETE /documents/{doc_id}"""

    doc_id: str
    chunks_deleted: int
    success: bool


# ---------------------------------------------------------------------------
# Search models
# ---------------------------------------------------------------------------


class SearchRequest(BaseModel):
    """Request body for POST /search"""

    query: str = Field(
        min_length=1,
        max_length=1000,
        description="Search query",
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of results to return",
    )
    mode: RetrievalMode = Field(
        default=RetrievalMode.HYBRID,
        description="Retrieval strategy: semantic, bm25, or hybrid",
    )
    rerank: bool = Field(
        default=True,
        description="Apply cross-encoder reranking to results",
    )
    semantic_weight: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        description="Weight for semantic results in hybrid mode (1-weight goes to BM25)",
    )
    source_filter: str | None = Field(
        default=None,
        description="Optional: only return results from this source path",
    )


class SearchHit(BaseModel):
    """A single search result."""

    rank: int
    score: float = Field(ge=0.0, le=1.0)
    text: str
    citation: str
    source: str
    chunk_id: str
    retrieval_mode: str = ""


class SearchResponse(BaseModel):
    """Response for POST /search"""

    query: str
    results: list[SearchHit]
    total_results: int
    retrieval_mode: str
    reranked: bool
    retrieval_time_ms: float


# ---------------------------------------------------------------------------
# Ask / RAG models
# ---------------------------------------------------------------------------


class AskRequest(BaseModel):
    """Request body for POST /ask and POST /ask/stream"""

    question: str = Field(
        min_length=3,
        max_length=1000,
        description="Natural language question",
    )
    top_k: int = Field(default=5, ge=1, le=20)
    mode: RetrievalMode = Field(default=RetrievalMode.HYBRID)
    rerank: bool = Field(default=True)
    provider: LLMProvider = Field(
        default=LLMProvider.MOCK,
        description="LLM provider for answer generation",
    )
    source_filter: str | None = None
    return_sources: bool = Field(
        default=True,
        description="Include source passages in response",
    )


class SourceCitation(BaseModel):
    """A source passage supporting the answer."""

    citation: str
    passage: str
    score: float = Field(ge=0.0, le=1.0)
    chunk_id: str


class AskResponse(BaseModel):
    """Response for POST /ask"""

    question: str
    answer: str
    answer_found: bool
    confidence: float = Field(ge=0.0, le=1.0)
    sources: list[SourceCitation] = Field(default_factory=list)
    llm_provider: str
    retrieval_mode: str
    total_time_ms: float


# ---------------------------------------------------------------------------
# Health and metrics
# ---------------------------------------------------------------------------


class ComponentStatus(BaseModel):
    """Status of a single system component."""

    name: str
    status: str  # "ok" | "degraded" | "down"
    details: str = ""


class HealthResponse(BaseModel):
    """Response for GET /health"""

    status: str  # "healthy" | "degraded" | "unhealthy"
    version: str
    timestamp: str
    components: list[ComponentStatus]
    index_size: int = 0


class MetricsSnapshot(BaseModel):
    """Response for GET /metrics"""

    uptime_seconds: float
    total_requests: int
    requests_by_endpoint: dict[str, int]
    avg_response_time_ms: float
    index_size: int
    documents_indexed: int


# ---------------------------------------------------------------------------
# Error models
# ---------------------------------------------------------------------------


class APIError(BaseModel):
    """Structured error response body."""

    error: str
    detail: str
    status_code: int
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class ValidationErrorDetail(BaseModel):
    """Pydantic validation error detail."""

    field: str
    message: str
    value: Any = None
