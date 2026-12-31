"""
Engineering Knowledge Base API
================================
A production-oriented FastAPI application providing hybrid RAG retrieval.

Endpoints:
  GET  /health              - Health check with component status
  GET  /metrics             - Request counts and latency metrics
  GET  /documents           - List all indexed documents
  POST /documents/ingest    - Ingest text content
  POST /documents/file      - Ingest uploaded file
  DELETE /documents/{id}    - Delete document and its chunks
  POST /search              - Semantic / BM25 / hybrid search
  POST /ask                 - RAG question answering with citations
  POST /ask/stream          - Streaming SSE answer (Server-Sent Events)

Usage (offline, no API key):
  uvicorn knowledge_api.app:app --reload
  curl http://localhost:8000/health
"""

from knowledge_api.models import (
    DocumentIngestRequest,
    DocumentIngestResponse,
    SearchRequest,
    SearchResponse,
    AskRequest,
    AskResponse,
    HealthResponse,
)

__version__ = "1.0.0"
__all__ = [
    "DocumentIngestRequest",
    "DocumentIngestResponse",
    "SearchRequest",
    "SearchResponse",
    "AskRequest",
    "AskResponse",
    "HealthResponse",
]
