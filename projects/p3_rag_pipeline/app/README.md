# Engineering Knowledge Base API

Part of the **AI Engineering Masterclass** — Portfolio Project P3.

A production-oriented FastAPI service that serves hybrid RAG retrieval over engineering documents. Semantic search + BM25 keyword search, fused with Reciprocal Rank Fusion, reranking, SSE streaming, and structured API documentation. **Works fully offline — no API key required.**

## Quick Start (Offline)

```bash
cd projects/p3_rag_pipeline/app

# Create virtual environment
uv venv && source .venv/bin/activate   # Linux/WSL2

# Install core dependencies
uv pip install fastapi uvicorn pydantic python-dotenv python-multipart

# Start the API server
uvicorn knowledge_api.app:app --reload --port 8000

# Test in another terminal:
curl http://localhost:8000/health
curl -X POST http://localhost:8000/api/v1/documents/ingest \
  -H "Content-Type: application/json" \
  -d '{"content": "RAG combines retrieval with generation.", "source": "intro.txt"}'
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{"query": "What is RAG?", "mode": "hybrid"}'

# Or open: http://localhost:8000/docs

# Run tests
uv pip install pytest httpx
python -m pytest tests/ -v
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /health | Health check with component status |
| GET | /metrics | Request counts, latency, index size |
| GET | /api/v1/documents | List indexed documents |
| POST | /api/v1/documents/ingest | Ingest text content (JSON) |
| POST | /api/v1/documents/file | Upload and ingest a file |
| DELETE | /api/v1/documents/{id} | Delete document |
| POST | /api/v1/search | Search: semantic/BM25/hybrid |
| POST | /api/v1/ask | RAG Q&A with citations |
| POST | /api/v1/ask/stream | Streaming SSE answer |
| GET | /docs | Interactive Swagger UI |

## Source Structure

```
app/
├── src/knowledge_api/
│   ├── models.py        # Pydantic request/response models
│   ├── retrieval.py     # BM25Index, RRF, mock reranker, RetrievalEngine
│   ├── dependencies.py  # FastAPI DI + AppState + MetricsTracker
│   ├── ingestion.py     # Stateless document ingestion service
│   └── app.py           # FastAPI app + all route handlers + SSE
├── tests/
│   ├── conftest.py      # Mock fixtures, dependency override
│   └── test_api.py      # 65+ integration + unit tests
├── pyproject.toml
└── .env.example
```

## Retrieval Modes

- **semantic**: Dense vector cosine similarity (MOCK embedder offline, or Gemini/OpenAI)
- **bm25**: Sparse keyword BM25 (pure Python, k1=1.5, b=0.75, always offline)
- **hybrid**: RRF fusion of semantic + BM25 + mock reranker (Jaccard + score blend)

## Running Tests

```bash
uv pip install pytest httpx
python -m pytest tests/ -v
python -m pytest tests/ --cov=knowledge_api --cov-report=term-missing
```

## Learning Resources

This project is part of the AI Engineering Masterclass. The full educational workbook:
`projects/p3_rag_pipeline/README.html`

Includes: Architecture docs, 8 guided labs, 3-level exercises, debugging guide, testing strategy, 18+ interview Q&As.
