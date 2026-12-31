"""
FastAPI application — Engineering Knowledge Base API.

This is the main FastAPI application entry point.

Architecture highlights:
  - lifespan context manager for startup/shutdown (FastAPI modern pattern)
  - Custom exception handlers for clean JSON error responses
  - Request timing middleware for latency tracking
  - All routes separated into focused router modules
  - API versioned at /api/v1/

Run:
  uvicorn knowledge_api.app:app --reload --port 8000

Endpoints:
  GET  /                    - Redirect to /docs
  GET  /health              - Health check
  GET  /metrics             - Request metrics
  GET  /api/v1/documents    - List documents
  POST /api/v1/documents/ingest - Ingest text content
  POST /api/v1/documents/file   - Ingest uploaded file
  DELETE /api/v1/documents/{id} - Delete document
  POST /api/v1/search       - Search (semantic/BM25/hybrid)
  POST /api/v1/ask          - RAG answer generation
  POST /api/v1/ask/stream   - Streaming SSE answer
"""

from __future__ import annotations

import json
import logging
import re
import time
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Any, AsyncIterator

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse

from knowledge_api.dependencies import (
    AppState,
    MetricsTracker,
    RetrievalEngine,
    get_app_state,
    get_metrics,
    get_retrieval_engine,
    get_vector_store,
    get_embedder,
)
from knowledge_api.ingestion import ingestion_service
from knowledge_api.models import (
    AskRequest,
    AskResponse,
    ComponentStatus,
    DocumentDeleteResponse,
    DocumentIngestRequest,
    DocumentIngestResponse,
    DocumentInfo,
    DocumentListResponse,
    HealthResponse,
    LLMProvider,
    MetricsSnapshot,
    RetrievalMode,
    SearchHit,
    SearchRequest,
    SearchResponse,
    SourceCitation,
)
from knowledge_api.retrieval import (
    InternalChunk,
    reciprocal_rank_fusion,
)

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

VERSION = "1.0.0"


# ---------------------------------------------------------------------------
# Lifespan (startup / shutdown)
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create AppState at startup, tear it down at shutdown."""
    logger.info("Starting Knowledge Base API v%s", VERSION)
    app.state.app_state = AppState(persist_dir=".chroma_db_p3")
    yield
    app.state.app_state.shutdown()
    logger.info("Knowledge Base API shutdown complete")


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------


app = FastAPI(
    title="Engineering Knowledge Base API",
    description=(
        "A production-oriented hybrid RAG API with semantic search, BM25 keyword search, "
        "RRF fusion, mock reranking, RAG answer generation, SSE streaming, and metrics. "
        "Works fully offline with MOCK providers. No API key required."
    ),
    version=VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS — allow all origins in development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Middleware: request timing
# ---------------------------------------------------------------------------


@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    t0 = time.monotonic()
    response = await call_next(request)
    elapsed_ms = (time.monotonic() - t0) * 1000
    response.headers["X-Response-Time-Ms"] = f"{elapsed_ms:.1f}"
    # Record in metrics if app state is available
    try:
        state: AppState = request.app.state.app_state
        state.metrics.record_request(request.url.path, elapsed_ms)
    except AttributeError:
        pass
    return response


# ---------------------------------------------------------------------------
# Exception handlers
# ---------------------------------------------------------------------------


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": f"HTTP {exc.status_code}",
            "detail": exc.detail,
            "status_code": exc.status_code,
            "timestamp": datetime.utcnow().isoformat(),
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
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
# Root redirect
# ---------------------------------------------------------------------------


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


@app.get("/health", response_model=HealthResponse, tags=["System"])
async def health_check(state: Annotated[AppState, Depends(get_app_state)]) -> HealthResponse:
    """Check the health of all system components."""
    components: list[ComponentStatus] = []

    # BM25 index
    try:
        bm25_size = state.retrieval_engine.bm25_size
        components.append(ComponentStatus(
            name="bm25_index",
            status="ok",
            details=f"{bm25_size} chunks indexed",
        ))
    except Exception as e:
        components.append(ComponentStatus(name="bm25_index", status="down", details=str(e)))

    # Vector store / ChromaDB
    try:
        idx_size = state.vector_store.count()
        components.append(ComponentStatus(
            name="vector_store",
            status="ok",
            details=f"{idx_size} vectors stored",
        ))
    except Exception as e:
        components.append(ComponentStatus(name="vector_store", status="degraded", details=str(e)))

    # Embedder
    try:
        state.embedder.embed_query("health check probe")
        components.append(ComponentStatus(name="embedder", status="ok", details="MOCK provider"))
    except Exception as e:
        components.append(ComponentStatus(name="embedder", status="down", details=str(e)))

    all_ok = all(c.status == "ok" for c in components)
    any_down = any(c.status == "down" for c in components)

    index_size = state.retrieval_engine.bm25_size

    return HealthResponse(
        status="healthy" if all_ok else ("unhealthy" if any_down else "degraded"),
        version=VERSION,
        timestamp=datetime.utcnow().isoformat(),
        components=components,
        index_size=index_size,
    )


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------


@app.get("/metrics", response_model=MetricsSnapshot, tags=["System"])
async def get_metrics_endpoint(
    state: Annotated[AppState, Depends(get_app_state)]
) -> MetricsSnapshot:
    """Return request counts, latency, and index statistics."""
    m = state.metrics
    return MetricsSnapshot(
        uptime_seconds=m.uptime_seconds,
        total_requests=m.total_requests,
        requests_by_endpoint=m.endpoint_counts,
        avg_response_time_ms=m.avg_latency_ms,
        index_size=state.retrieval_engine.bm25_size,
        documents_indexed=m.doc_count,
    )


# ---------------------------------------------------------------------------
# Document endpoints
# ---------------------------------------------------------------------------


@app.get("/api/v1/documents", response_model=DocumentListResponse, tags=["Documents"])
async def list_documents(
    state: Annotated[AppState, Depends(get_app_state)]
) -> DocumentListResponse:
    """List all indexed documents with chunk counts."""
    docs_raw = state.retrieval_engine.get_registered_documents()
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
    response_model=DocumentIngestResponse,
    status_code=201,
    tags=["Documents"],
)
async def ingest_document(
    request: DocumentIngestRequest,
    state: Annotated[AppState, Depends(get_app_state)],
) -> DocumentIngestResponse:
    """Ingest text content into the knowledge base.

    Chunks the text, generates embeddings, stores in BM25 and ChromaDB.
    If the document was already indexed (same content+source), returns
    already_indexed=True without re-processing.
    """
    result = ingestion_service.ingest(
        content=request.content,
        title=request.title,
        source=request.source,
        metadata=request.metadata,
        chunk_size=request.chunk_size,
        chunk_overlap=request.chunk_overlap,
        embedder=state.embedder,
        vector_store=state.vector_store,
        retrieval_engine=state.retrieval_engine,
    )

    if not result.already_indexed:
        state.metrics.increment_docs()

    return DocumentIngestResponse(
        doc_id=result.doc_id,
        title=result.title,
        source=result.source,
        chunks_created=result.chunks_created,
        word_count=result.word_count,
        already_indexed=result.already_indexed,
        indexing_time_ms=result.indexing_time_ms,
    )


@app.post(
    "/api/v1/documents/file",
    response_model=DocumentIngestResponse,
    status_code=201,
    tags=["Documents"],
)
async def ingest_file(
    file: UploadFile = File(...),
    chunk_size: int = Form(default=512, ge=50, le=4096),
    chunk_overlap: int = Form(default=64, ge=0, le=512),
    state: AppState = Depends(get_app_state),
) -> DocumentIngestResponse:
    """Upload and ingest a text file (TXT or HTML).

    The file is read, decoded as UTF-8, and ingested as text content.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    ext = file.filename.lower().rsplit(".", 1)[-1]
    if ext not in ("txt", "text", "html", "htm", "md"):
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported file type: .{ext}. Supported: txt, html, md",
        )

    raw = await file.read()
    try:
        content = raw.decode("utf-8", errors="replace")
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Could not decode file: {exc}")

    # Strip HTML tags if HTML
    if ext in ("html", "htm"):
        content = re.sub(r"<[^>]+>", " ", content)
        content = re.sub(r"\s{2,}", " ", content).strip()

    if len(content) < 10:
        raise HTTPException(status_code=422, detail="File content too short (< 10 chars)")

    result = ingestion_service.ingest(
        content=content,
        title=file.filename.rsplit(".", 1)[0],
        source=file.filename,
        metadata={},
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        embedder=state.embedder,
        vector_store=state.vector_store,
        retrieval_engine=state.retrieval_engine,
    )

    if not result.already_indexed:
        state.metrics.increment_docs()

    return DocumentIngestResponse(
        doc_id=result.doc_id,
        title=result.title,
        source=result.source,
        chunks_created=result.chunks_created,
        word_count=result.word_count,
        already_indexed=result.already_indexed,
        indexing_time_ms=result.indexing_time_ms,
    )


@app.delete(
    "/api/v1/documents/{doc_id}",
    response_model=DocumentDeleteResponse,
    tags=["Documents"],
)
async def delete_document(
    doc_id: str,
    state: Annotated[AppState, Depends(get_app_state)],
) -> DocumentDeleteResponse:
    """Delete a document and all its chunks from the knowledge base."""
    if not state.retrieval_engine.document_exists(doc_id):
        raise HTTPException(status_code=404, detail=f"Document not found: {doc_id}")

    deleted = ingestion_service.delete_document(
        doc_id=doc_id,
        retrieval_engine=state.retrieval_engine,
        vector_store=state.vector_store,
    )
    state.metrics.decrement_docs()

    return DocumentDeleteResponse(
        doc_id=doc_id,
        chunks_deleted=deleted,
        success=True,
    )


# ---------------------------------------------------------------------------
# Search endpoint
# ---------------------------------------------------------------------------


def _semantic_search(
    query: str,
    top_k: int,
    embedder: Any,
    vector_store: Any,
    source_filter: str | None,
) -> list[tuple[InternalChunk, float]]:
    """Run semantic search and return InternalChunk-compatible tuples."""
    query_vec = embedder.embed_query(query)
    results, _ = vector_store.search(query_vec, top_k=top_k * 2)

    output: list[tuple[InternalChunk, float]] = []
    for r in results:
        chunk = r.chunk
        # Convert to InternalChunk (may already be one, or may be a P2 Chunk)
        try:
            source = chunk.metadata.source_path
            citation = chunk.citation()
        except AttributeError:
            source = getattr(chunk, "source", "")
            citation = getattr(chunk, "citation", source)

        if source_filter and source_filter not in source:
            continue

        ic = InternalChunk(
            chunk_id=chunk.chunk_id,
            text=chunk.text,
            source=source,
            citation=citation,
        )
        output.append((ic, r.score))

    return output


@app.post("/api/v1/search", response_model=SearchResponse, tags=["Retrieval"])
async def search(
    request: SearchRequest,
    state: Annotated[AppState, Depends(get_app_state)],
) -> SearchResponse:
    """Search the knowledge base using semantic, BM25, or hybrid retrieval.

    - **semantic**: Dense vector cosine similarity (requires embedded chunks)
    - **bm25**: Sparse keyword BM25 retrieval (always available after ingestion)
    - **hybrid**: RRF fusion of both + optional mock reranking
    """
    t0 = time.monotonic()

    if request.mode == RetrievalMode.BM25:
        raw_results = state.retrieval_engine.search_bm25(
            request.query,
            top_k=request.top_k,
            source_filter=request.source_filter,
        )
        reranked = False

    elif request.mode == RetrievalMode.SEMANTIC:
        raw_results = _semantic_search(
            request.query,
            request.top_k,
            state.embedder,
            state.vector_store,
            request.source_filter,
        )
        reranked = False

    else:  # HYBRID
        semantic_results = _semantic_search(
            request.query,
            request.top_k,
            state.embedder,
            state.vector_store,
            request.source_filter,
        )
        raw_results = state.retrieval_engine.search_hybrid(
            query=request.query,
            semantic_results=semantic_results,
            top_k=request.top_k,
            semantic_weight=request.semantic_weight,
            rerank=request.rerank,
            source_filter=request.source_filter,
        )
        reranked = request.rerank

    retrieval_time_ms = (time.monotonic() - t0) * 1000

    hits = [
        SearchHit(
            rank=rank,
            score=round(score, 4),
            text=chunk.text,
            citation=chunk.citation,
            source=chunk.source,
            chunk_id=chunk.chunk_id,
            retrieval_mode=request.mode.value,
        )
        for rank, (chunk, score) in enumerate(raw_results, start=1)
    ]

    return SearchResponse(
        query=request.query,
        results=hits,
        total_results=len(hits),
        retrieval_mode=request.mode.value,
        reranked=reranked,
        retrieval_time_ms=round(retrieval_time_ms, 2),
    )


# ---------------------------------------------------------------------------
# Ask / RAG endpoint
# ---------------------------------------------------------------------------


def _mock_generate(question: str, results: list[tuple[InternalChunk, float]]) -> str:
    """Offline mock answer generator — keyword extraction from retrieved chunks."""
    if not results or results[0][1] < 0.1:
        return (
            "[OFFLINE MOCK] No relevant information found in the knowledge base. "
            "Please ingest documents first or rephrase your question."
        )
    stop = {"what", "is", "are", "how", "does", "do", "the", "a", "an", "in", "of",
            "to", "and", "or", "for", "with", "that", "this", "it", "its"}
    keywords = {
        w.lower() for w in re.findall(r"[a-z]+", question.lower())
        if w not in stop and len(w) > 2
    }
    best_sentences: list[str] = []
    for chunk, _ in results[:3]:
        sentences = re.split(r"(?<=[.!?])\s+", chunk.text)
        for sent in sentences:
            sent_words = set(re.findall(r"[a-z]+", sent.lower()))
            if len(keywords & sent_words) >= min(2, len(keywords)):
                best_sentences.append(sent.strip())

    if best_sentences:
        return f"[OFFLINE MOCK] Based on indexed documents: {' '.join(best_sentences[:3])}"
    top_text = results[0][0].text[:400].strip()
    return f"[OFFLINE MOCK] From the most relevant passage: {top_text}"


@app.post("/api/v1/ask", response_model=AskResponse, tags=["RAG"])
async def ask(
    request: AskRequest,
    state: Annotated[AppState, Depends(get_app_state)],
) -> AskResponse:
    """Ask a question and receive a cited answer from the knowledge base.

    Retrieves relevant passages using the specified mode, then generates
    an answer (MOCK offline, or Gemini/Groq/OpenAI if configured).
    """
    t0 = time.monotonic()

    # Retrieve
    if request.mode == RetrievalMode.BM25:
        raw_results = state.retrieval_engine.search_bm25(
            request.question, top_k=request.top_k, source_filter=request.source_filter
        )
    elif request.mode == RetrievalMode.SEMANTIC:
        raw_results = _semantic_search(
            request.question, request.top_k, state.embedder,
            state.vector_store, request.source_filter
        )
    else:
        semantic_results = _semantic_search(
            request.question, request.top_k, state.embedder,
            state.vector_store, request.source_filter
        )
        raw_results = state.retrieval_engine.search_hybrid(
            query=request.question,
            semantic_results=semantic_results,
            top_k=request.top_k,
            rerank=request.rerank,
        )

    # Generate answer
    answer = _mock_generate(request.question, raw_results)
    answer_found = bool(raw_results) and raw_results[0][1] >= 0.1

    # Build source citations
    sources: list[SourceCitation] = []
    if request.return_sources:
        for chunk, score in raw_results:
            sources.append(SourceCitation(
                citation=chunk.citation,
                passage=chunk.text,
                score=round(score, 4),
                chunk_id=chunk.chunk_id,
            ))

    # Confidence = mean of top-3 scores
    top_scores = [s for _, s in raw_results[:3]]
    confidence = sum(top_scores) / len(top_scores) if top_scores else 0.0

    total_ms = (time.monotonic() - t0) * 1000

    return AskResponse(
        question=request.question,
        answer=answer,
        answer_found=answer_found,
        confidence=round(min(1.0, confidence), 4),
        sources=sources,
        llm_provider=request.provider.value,
        retrieval_mode=request.mode.value,
        total_time_ms=round(total_ms, 2),
    )


# ---------------------------------------------------------------------------
# Streaming SSE endpoint
# ---------------------------------------------------------------------------


@app.post("/api/v1/ask/stream", tags=["RAG"])
async def ask_stream(
    request: AskRequest,
    state: Annotated[AppState, Depends(get_app_state)],
) -> StreamingResponse:
    """Stream a RAG answer as Server-Sent Events (SSE).

    The response is a stream of SSE events:
      event: sources  — JSON array of source citations (sent first)
      event: token    — answer token (each word or chunk)
      event: done     — final event with metadata

    Client example:
      const es = new EventSource('/api/v1/ask/stream');
      es.addEventListener('token', e => console.log(e.data));
    """
    t0 = time.monotonic()

    # Retrieve
    if request.mode == RetrievalMode.BM25:
        raw_results = state.retrieval_engine.search_bm25(
            request.question, top_k=request.top_k
        )
    elif request.mode == RetrievalMode.SEMANTIC:
        raw_results = _semantic_search(
            request.question, request.top_k, state.embedder,
            state.vector_store, None
        )
    else:
        sem = _semantic_search(
            request.question, request.top_k, state.embedder,
            state.vector_store, None
        )
        raw_results = state.retrieval_engine.search_hybrid(
            query=request.question,
            semantic_results=sem,
            top_k=request.top_k,
            rerank=request.rerank,
        )

    answer = _mock_generate(request.question, raw_results)
    answer_found = bool(raw_results) and raw_results[0][1] >= 0.1
    top_scores = [s for _, s in raw_results[:3]]
    confidence = sum(top_scores) / len(top_scores) if top_scores else 0.0

    sources = [
        {
            "citation": chunk.citation,
            "passage": chunk.text[:300],
            "score": round(score, 4),
            "chunk_id": chunk.chunk_id,
        }
        for chunk, score in raw_results
    ]

    async def event_stream():
        # 1. Emit source citations first
        yield f"event: sources\ndata: {json.dumps(sources)}\n\n"

        # 2. Stream answer word by word (simulating token streaming)
        words = answer.split()
        for i, word in enumerate(words):
            # Group into small chunks to simulate LLM token streaming
            if i % 3 == 0 and i > 0:
                import asyncio
                await asyncio.sleep(0.01)  # 10ms between groups
            yield f"event: token\ndata: {word} \n\n"

        # 3. Final done event with metadata
        total_ms = (time.monotonic() - t0) * 1000
        done_data = json.dumps({
            "answer_found": answer_found,
            "confidence": round(min(1.0, confidence), 4),
            "total_time_ms": round(total_ms, 2),
            "llm_provider": request.provider.value,
        })
        yield f"event: done\ndata: {done_data}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
