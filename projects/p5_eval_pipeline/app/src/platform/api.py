"""
FastAPI application for the Production AI Engineering Platform.

Integrates all platform modules into a production-grade REST API:
  - Document ingestion, search, Q&A with citations
  - Evaluation endpoint (RAGAS-inspired metrics)
  - Health checks with component status
  - Metrics endpoint
  - API key authentication
  - Rate limiting
  - Request tracing (request ID per request)
  - Timing middleware
  - Structured error responses

Run:
    uvicorn platform.api:app --reload --port 8000

Test (offline, no key needed with default config):
    curl -H "X-API-Key: dev-key-123" http://localhost:8000/health
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Any, AsyncIterator

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse

from platform.config import Settings, get_settings
from platform.evaluation import RAGEvaluator
from platform.models import (
    AskRequest,
    AskResponse,
    ComponentStatus,
    DocumentDeleteResponse,
    DocumentInfo,
    DocumentListResponse,
    EvalRequest,
    EvalResponse,
    ErrorResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    MetricsSnapshot,
    SearchHit,
    SearchRequest,
    SearchResponse,
    SourceCitation,
)
from platform.observability import metrics, set_request_id
from platform.rag import RAGPipeline
from platform.security import check_rate_limit, verify_api_key

logger = logging.getLogger(__name__)

VERSION = "1.0.0"


# ---------------------------------------------------------------------------
# Platform state
# ---------------------------------------------------------------------------


class PlatformState:
    """Shared application state created at startup."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.rag = RAGPipeline()
        self.evaluator = RAGEvaluator()
        logger.info(
            "PlatformState initialised (offline=%s, auth=%s)",
            settings.is_offline,
            settings.auth_enabled,
        )

    def shutdown(self) -> None:
        logger.info("PlatformState shutdown")


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create platform state at startup, tear down at shutdown."""
    settings = get_settings()
    settings.configure_logging()
    logger.info("Starting Production AI Engineering Platform v%s", VERSION)
    app.state.platform = PlatformState(settings)
    yield
    app.state.platform.shutdown()
    logger.info("Platform shutdown complete")


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------


app = FastAPI(
    title="Production AI Engineering Platform",
    description=(
        "Capstone platform integrating RAG, evaluation, observability, "
        "security, and streaming. Works fully offline. No API key required."
    ),
    version=VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Middleware: request ID + timing
# ---------------------------------------------------------------------------


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    set_request_id(request_id)
    t0 = time.monotonic()

    response = await call_next(request)
    elapsed_ms = (time.monotonic() - t0) * 1000

    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time-Ms"] = f"{elapsed_ms:.1f}"

    # Update global metrics
    is_error = response.status_code >= 400
    try:
        metrics.record_request(request.url.path, elapsed_ms, error=is_error)
        metrics.set_doc_count(len(request.app.state.platform.rag.list_documents()))
        metrics.set_index_size(request.app.state.platform.rag.index_size)
    except Exception:
        pass

    return response


# ---------------------------------------------------------------------------
# Exception handlers
# ---------------------------------------------------------------------------


@app.exception_handler(HTTPException)
async def http_exc_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": f"HTTP {exc.status_code}",
            "detail": exc.detail,
            "status_code": exc.status_code,
            "request_id": request.headers.get("X-Request-ID", ""),
            "timestamp": datetime.utcnow().isoformat(),
        },
    )


@app.exception_handler(Exception)
async def generic_exc_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception: %s", exc)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal Server Error",
            "detail": str(exc),
            "status_code": 500,
            "timestamp": datetime.utcnow().isoformat(),
        },
    )


# ---------------------------------------------------------------------------
# Platform dependency
# ---------------------------------------------------------------------------


def get_platform(request: Request) -> PlatformState:
    return request.app.state.platform


# ---------------------------------------------------------------------------
# Root
# ---------------------------------------------------------------------------


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check(
    platform: Annotated[PlatformState, Depends(get_platform)]
) -> HealthResponse:
    """Health check with component status."""
    components: list[ComponentStatus] = []

    # RAG pipeline
    try:
        idx = platform.rag.index_size
        components.append(ComponentStatus(
            name="rag_pipeline", status="ok", details=f"{idx} chunks indexed"
        ))
    except Exception as e:
        components.append(ComponentStatus(name="rag_pipeline", status="down", details=str(e)))

    # Evaluation
    components.append(ComponentStatus(name="evaluator", status="ok", details="RAGAS-proxy offline"))

    # Settings
    settings = platform.settings
    components.append(ComponentStatus(
        name="settings", status="ok",
        details=f"env={settings.environment} offline={settings.is_offline}"
    ))

    all_ok = all(c.status == "ok" for c in components)
    any_down = any(c.status == "down" for c in components)
    snap = metrics.snapshot()

    return HealthResponse(
        status="healthy" if all_ok else ("unhealthy" if any_down else "degraded"),
        version=VERSION,
        timestamp=datetime.utcnow().isoformat(),
        environment=settings.environment,
        components=components,
        uptime_seconds=snap["uptime_seconds"],
    )


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------


@app.get("/metrics", response_model=MetricsSnapshot, tags=["System"])
async def get_metrics(
    platform: Annotated[PlatformState, Depends(get_platform)]
) -> MetricsSnapshot:
    """Request and system metrics."""
    snap = metrics.snapshot()
    return MetricsSnapshot(
        uptime_seconds=snap["uptime_seconds"],
        total_requests=snap["total_requests"],
        requests_by_endpoint=snap["requests_by_endpoint"],
        avg_response_time_ms=snap["avg_response_time_ms"],
        documents_indexed=snap["documents_indexed"],
        index_size=snap["index_size"],
        error_count=snap["error_count"],
    )


# ---------------------------------------------------------------------------
# Document endpoints
# ---------------------------------------------------------------------------


@app.get("/api/v1/documents", response_model=DocumentListResponse, tags=["Documents"])
async def list_documents(
    platform: Annotated[PlatformState, Depends(get_platform)],
    _auth: str = Depends(verify_api_key),
) -> DocumentListResponse:
    """List all indexed documents."""
    docs_raw = platform.rag.list_documents()
    docs = [
        DocumentInfo(
            doc_id=d["doc_id"],
            title=d.get("title", ""),
            source=d.get("source", ""),
            chunk_count=d.get("chunk_count", 0),
        )
        for d in docs_raw
    ]
    return DocumentListResponse(documents=docs, total=len(docs))


@app.post(
    "/api/v1/documents/ingest",
    response_model=IngestResponse,
    status_code=201,
    tags=["Documents"],
    dependencies=[Depends(check_rate_limit)],
)
async def ingest_document(
    request: IngestRequest,
    platform: Annotated[PlatformState, Depends(get_platform)],
    _auth: str = Depends(verify_api_key),
) -> IngestResponse:
    """Ingest a document into the knowledge base."""
    result = platform.rag.ingest(
        content=request.content,
        title=request.title,
        source=request.source,
        metadata=request.metadata,
        chunk_size=request.chunk_size,
        chunk_overlap=request.chunk_overlap,
    )
    return IngestResponse(**result)


@app.post(
    "/api/v1/documents/file",
    response_model=IngestResponse,
    status_code=201,
    tags=["Documents"],
)
async def ingest_file(
    file: UploadFile = File(...),
    chunk_size: int = Form(default=512),
    platform: PlatformState = Depends(get_platform),
    _auth: str = Depends(verify_api_key),
) -> IngestResponse:
    """Upload and ingest a text/HTML file."""
    if not file.filename:
        raise HTTPException(400, "Filename required")
    ext = file.filename.lower().rsplit(".", 1)[-1]
    if ext not in ("txt", "text", "html", "htm", "md"):
        raise HTTPException(422, f"Unsupported file type: .{ext}")
    raw = await file.read()
    content = raw.decode("utf-8", errors="replace")
    if len(content) < 10:
        raise HTTPException(422, "File content too short")
    result = platform.rag.ingest(
        content=content,
        title=file.filename.rsplit(".", 1)[0],
        source=file.filename,
        metadata={},
        chunk_size=chunk_size,
    )
    return IngestResponse(**result)


@app.delete(
    "/api/v1/documents/{doc_id}",
    response_model=DocumentDeleteResponse,
    tags=["Documents"],
)
async def delete_document(
    doc_id: str,
    platform: Annotated[PlatformState, Depends(get_platform)],
    _auth: str = Depends(verify_api_key),
) -> DocumentDeleteResponse:
    """Delete a document from the knowledge base."""
    if not platform.rag.document_exists(doc_id):
        raise HTTPException(404, f"Document not found: {doc_id}")
    deleted = platform.rag.delete_document(doc_id)
    return DocumentDeleteResponse(doc_id=doc_id, chunks_deleted=deleted, success=True)


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------


@app.post("/api/v1/search", response_model=SearchResponse, tags=["RAG"])
async def search(
    request: SearchRequest,
    platform: Annotated[PlatformState, Depends(get_platform)],
    _auth: str = Depends(verify_api_key),
) -> SearchResponse:
    """Search the knowledge base."""
    t0 = time.monotonic()
    results = platform.rag.search(
        query=request.query,
        mode=request.mode.value,
        top_k=request.top_k,
        source_filter=request.source_filter,
        sem_weight=request.semantic_weight,
    )
    hits = [
        SearchHit(
            rank=rank,
            score=round(score, 4),
            text=chunk.text,
            citation=chunk.citation,
            source=chunk.source,
            chunk_id=chunk.chunk_id,
        )
        for rank, (chunk, score) in enumerate(results, start=1)
    ]
    return SearchResponse(
        query=request.query,
        results=hits,
        total_results=len(hits),
        retrieval_mode=request.mode.value,
        retrieval_time_ms=round((time.monotonic() - t0) * 1000, 2),
    )


# ---------------------------------------------------------------------------
# Ask / RAG
# ---------------------------------------------------------------------------


@app.post("/api/v1/ask", response_model=AskResponse, tags=["RAG"])
async def ask(
    request: AskRequest,
    platform: Annotated[PlatformState, Depends(get_platform)],
    _auth: str = Depends(verify_api_key),
) -> AskResponse:
    """Answer a question using RAG with citations."""
    result = platform.rag.ask(
        question=request.question,
        mode=request.mode.value,
        top_k=request.top_k,
    )
    sources: list[SourceCitation] = []
    if request.return_sources:
        for chunk, score in result["chunks"]:
            sources.append(SourceCitation(
                citation=chunk.citation,
                passage=chunk.text[:400],
                score=round(score, 4),
                chunk_id=chunk.chunk_id,
            ))
    return AskResponse(
        question=request.question,
        answer=result["answer"],
        answer_found=result["answer_found"],
        confidence=result["confidence"],
        sources=sources,
        llm_provider=request.provider.value,
        retrieval_mode=request.mode.value,
        total_time_ms=round(result["total_time_ms"], 2),
    )


@app.post("/api/v1/ask/stream", tags=["RAG"])
async def ask_stream(
    request: AskRequest,
    platform: Annotated[PlatformState, Depends(get_platform)],
    _auth: str = Depends(verify_api_key),
) -> StreamingResponse:
    """Stream a RAG answer as Server-Sent Events."""
    t0 = time.monotonic()
    result = platform.rag.ask(
        question=request.question,
        mode=request.mode.value,
        top_k=request.top_k,
    )
    sources = [
        {"citation": c.citation, "passage": c.text[:300], "score": round(s, 4), "chunk_id": c.chunk_id}
        for c, s in result["chunks"]
    ]

    async def event_stream():
        yield f"event: sources\ndata: {json.dumps(sources)}\n\n"
        for word in result["answer"].split():
            yield f"event: token\ndata: {word} \n\n"
        done_data = json.dumps({
            "answer_found": result["answer_found"],
            "confidence": result["confidence"],
            "total_time_ms": round((time.monotonic() - t0) * 1000, 2),
        })
        yield f"event: done\ndata: {done_data}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------


@app.post("/api/v1/evaluate", response_model=EvalResponse, tags=["Evaluation"])
async def evaluate(
    request: EvalRequest,
    platform: Annotated[PlatformState, Depends(get_platform)],
    _auth: str = Depends(verify_api_key),
) -> EvalResponse:
    """Evaluate RAG quality using RAGAS-inspired offline metrics."""
    result = platform.evaluator.evaluate_batch(request.samples)
    return EvalResponse(
        sample_count=result["sample_count"],
        metrics=result["metrics"],
        per_sample_scores=result["per_sample_scores"],
        evaluation_time_ms=result["evaluation_time_ms"],
    )
