"""
Production AI Engineering Platform — P5
=========================================
A complete production platform integrating:
  - FastAPI backend with lifespan, middleware, auth
  - RAG pipeline (chunking, embedding, vector store)
  - LangGraph agent workflow
  - MCP tool integration
  - Evaluation framework (RAGAS-inspired)
  - Observability (structured logging, metrics, tracing)
  - Security (API key auth, rate limiting, secrets)
  - Docker packaging and Docker Compose
  - GitHub Actions CI

Works fully offline. All providers have MOCK implementations.
No API keys required to run.

Modules:
    config    - Pydantic settings management
    models    - All Pydantic data models
    rag       - RAG pipeline (ingest, chunk, embed, retrieve)
    agent     - LangGraph agent workflow
    evaluation - RAGAS-inspired evaluation metrics
    observability - Logging, metrics, tracing
    security  - API key auth, rate limiting
    api       - FastAPI application and routes
    health    - Health checks and metrics endpoints

Usage (offline):
    uvicorn platform.api:app --reload --port 8000

Demo:
    python -m platform.cli --demo
"""

__version__ = "1.0.0"
