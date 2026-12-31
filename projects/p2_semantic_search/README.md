# Project 2: Offline Semantic Search Engine for Engineering Test Reports

**Volume 2 Mini-Project** | Chapters 7–9 | AI Engineering Masterclass

## Overview

A complete offline-capable semantic search engine for synthetic engineering test reports.
Built with Sentence Transformers (local embedding), ChromaDB (persistent vector store),
and FAISS (high-performance ANN search). Zero API calls required after initial model download.

## Architecture

```
Engineering Test Reports (JSON)
         ↓
   Sentence Transformer            ← all-MiniLM-L6-v2 (384-dim, local, offline)
   "BT connection dropped"
         ↓
   [0.12, -0.34, 0.87, ...]       ← 384-dim embedding vector
         ↓
   ChromaDB PersistentClient       ← stores embeddings + metadata on disk
         ↓
   HNSW ANN Index (via FAISS)      ← O(log n) similarity search
         ↓
   Metadata Filtering              ← severity, category, component filters
         ↓
   Ranked Search Results           ← similarity score + snippet + metadata
```

## Features

- **100% offline** after first model download (~90MB)
- **500 synthetic test reports** across 14 failure categories
- **Persistent storage** — survives Python restart without re-embedding
- **Natural language queries** — "BT audio dropped during streaming"
- **Metadata filtering** — severity=critical, category=bluetooth
- **Interactive CLI** — with shorthand prefixes (bt:, fw:, critical:)
- **Export to JSON** — batch search results export
- **Comprehensive tests** — 11 pytest tests validating search quality

## Quick Start

```bash
# 1. Setup environment (WSL2 / Ubuntu)
cd ~/projects
uv init p2_semantic_search && cd p2_semantic_search
uv sync

# 2. Generate synthetic dataset (500 test reports)
uv run python src/generate_dataset.py

# 3. Build the search index (embeds all 500 reports, saves to disk)
uv run python src/build_index.py

# 4. Interactive search
uv run python src/search_engine.py

# 5. Run tests
uv run pytest tests/ -v
```

## Search Examples

```
Search > bluetooth audio disconnection
  Found 5 results in 12.3ms
  1. [0.891] [high    ] [bluetooth  ] BT Connection Dropout #1
  2. [0.863] [high    ] [bluetooth  ] A2DP Stream Interruption #3

Search > bt: firmware verification failure
  [category=bluetooth filter active]
  Found 2 results in 8.1ms

Search > critical: flash write error
  [severity=critical filter active]
  Found 3 results in 9.4ms
```

## Project Structure

```
p2_semantic_search/
├── pyproject.toml
├── README.md
├── data/
│   └── test_reports.json         # 500 synthetic reports
├── search_db/                    # ChromaDB persistent index (auto-created)
├── src/
│   ├── generate_dataset.py       # Generate 500 synthetic test reports
│   ├── build_index.py            # Embed and index all reports
│   ├── search_engine.py          # Main search engine + CLI
│   ├── similarity_metrics.py     # Ch 7: cosine, euclidean from scratch
│   ├── embedding_provider.py     # Ch 7: unified embedding provider
│   └── hybrid_search.py          # Ch 8: BM25 + semantic + RRF
└── tests/
    ├── test_search_engine.py     # Integration tests
    └── test_similarity_metrics.py # Unit tests
```

## Key Learning Outcomes

After completing this project you will be able to:

1. **Implement semantic search from scratch** — cosine similarity, brute force, HNSW
2. **Build a persistent vector store** — ChromaDB collections, upsert, filtered queries
3. **Understand embedding tradeoffs** — dimension, speed, quality, offline vs API
4. **Apply similarity thresholds** — prevent false positives in production RAG
5. **Use hybrid search** — combine BM25 + semantic for best retrieval quality
6. **Write production-quality search code** — type hints, logging, error handling

## Technology Stack

| Component | Library | Version | Notes |
|-----------|---------|---------|-------|
| Embedding | sentence-transformers | >=2.6.0 | all-MiniLM-L6-v2, offline |
| Vector DB | chromadb | >=0.4.0 | persistent local storage |
| ANN Search | faiss-cpu | >=1.7.4 | HNSW + IVF+PQ |
| Keyword Search | rank-bm25 | >=0.2.2 | hybrid search component |
| Testing | pytest | >=8.0.0 | 11 tests |

## This Project Builds Toward

- **Project 3**: Engineering Knowledge Base API (FastAPI + RAG, Ch 10–15)
- **Project 5**: Production AI Platform (Qdrant, full RAG pipeline, Ch 30–34)
