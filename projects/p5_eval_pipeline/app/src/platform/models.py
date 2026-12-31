"""
All Pydantic data models for the Production AI Engineering Platform.

Design: Separate request/response models from internal data models.
Never expose internal implementation types in API responses.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class RetrievalMode(str, Enum):
    SEMANTIC = "semantic"
    BM25 = "bm25"
    HYBRID = "hybrid"


class LLMProvider(str, Enum):
    MOCK = "mock"
    GEMINI = "gemini"
    GROQ = "groq"
    OPENAI = "openai"


class DocumentStatus(str, Enum):
    PENDING = "pending"
    INDEXED = "indexed"
    FAILED = "failed"


# ---------------------------------------------------------------------------
# RAG models
# ---------------------------------------------------------------------------


class IngestRequest(BaseModel):
    content: str = Field(min_length=10, max_length=100000)
    title: str = Field(default="", max_length=500)
    source: str = Field(default="api", max_length=500)
    metadata: dict[str, str] = Field(default_factory=dict)
    chunk_size: int = Field(default=512, ge=50, le=4096)
    chunk_overlap: int = Field(default=64, ge=0, le=512)


class IngestResponse(BaseModel):
    doc_id: str
    title: str
    source: str
    chunks_created: int
    word_count: int
    already_indexed: bool
    indexing_time_ms: float


class DocumentInfo(BaseModel):
    doc_id: str
    title: str
    source: str
    chunk_count: int
    indexed_at: str = ""


class DocumentListResponse(BaseModel):
    documents: list[DocumentInfo]
    total: int


class DocumentDeleteResponse(BaseModel):
    doc_id: str
    chunks_deleted: int
    success: bool


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    mode: RetrievalMode = Field(default=RetrievalMode.HYBRID)
    top_k: int = Field(default=5, ge=1, le=20)
    source_filter: str | None = None
    semantic_weight: float = Field(default=0.6, ge=0.0, le=1.0)
    rerank: bool = Field(default=True)


class SearchHit(BaseModel):
    rank: int
    score: float
    text: str
    citation: str
    source: str
    chunk_id: str


class SearchResponse(BaseModel):
    query: str
    results: list[SearchHit]
    total_results: int
    retrieval_mode: str
    retrieval_time_ms: float


class AskRequest(BaseModel):
    question: str = Field(min_length=5, max_length=2000)
    mode: RetrievalMode = Field(default=RetrievalMode.HYBRID)
    provider: LLMProvider = Field(default=LLMProvider.MOCK)
    top_k: int = Field(default=5, ge=1, le=20)
    return_sources: bool = Field(default=True)
    stream: bool = Field(default=False)


class SourceCitation(BaseModel):
    citation: str
    passage: str
    score: float
    chunk_id: str


class AskResponse(BaseModel):
    question: str
    answer: str
    answer_found: bool
    confidence: float
    sources: list[SourceCitation]
    llm_provider: str
    retrieval_mode: str
    total_time_ms: float


# ---------------------------------------------------------------------------
# Agent models
# ---------------------------------------------------------------------------


class AgentRequest(BaseModel):
    task: str = Field(min_length=5, max_length=2000)
    provider: LLMProvider = Field(default=LLMProvider.MOCK)
    max_iterations: int = Field(default=10, ge=1, le=20)


class AgentResponse(BaseModel):
    task: str
    answer: str
    status: str
    iterations_used: int
    tools_called: list[str]
    total_time_ms: float


# ---------------------------------------------------------------------------
# Evaluation models
# ---------------------------------------------------------------------------


class EvalSample(BaseModel):
    question: str
    generated_answer: str
    ground_truth: str = ""
    retrieved_contexts: list[str] = Field(default_factory=list)
    expected_context: str = ""


class EvalMetrics(BaseModel):
    faithfulness: float = Field(ge=0.0, le=1.0, description="Answer grounded in context")
    answer_relevance: float = Field(ge=0.0, le=1.0, description="Answer relevant to question")
    context_recall: float = Field(ge=0.0, le=1.0, description="Context covers ground truth")
    context_precision: float = Field(ge=0.0, le=1.0, description="Retrieved context precision")
    overall_score: float = Field(ge=0.0, le=1.0)
    latency_ms: float = 0.0


class EvalRequest(BaseModel):
    samples: list[EvalSample] = Field(min_length=1, max_length=100)


class EvalResponse(BaseModel):
    sample_count: int
    metrics: EvalMetrics
    per_sample_scores: list[dict[str, Any]] = Field(default_factory=list)
    evaluation_time_ms: float


# ---------------------------------------------------------------------------
# Health and system models
# ---------------------------------------------------------------------------


class ComponentStatus(BaseModel):
    name: str
    status: str
    details: str = ""


class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: str
    environment: str
    components: list[ComponentStatus]
    uptime_seconds: float


class MetricsSnapshot(BaseModel):
    uptime_seconds: float
    total_requests: int
    requests_by_endpoint: dict[str, int]
    avg_response_time_ms: float
    documents_indexed: int
    index_size: int
    error_count: int


# ---------------------------------------------------------------------------
# Error models
# ---------------------------------------------------------------------------


class ErrorResponse(BaseModel):
    error: str
    detail: str
    status_code: int
    request_id: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
