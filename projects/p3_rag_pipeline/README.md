# Project 3: Production RAG Pipeline

**AI Engineering Masterclass — Vol 3 Capstone**

## Overview
Build a complete production-ready RAG (Retrieval-Augmented Generation) pipeline from scratch. This project integrates everything from Volumes 1–3: LLM APIs, embeddings, vector search, and answer generation with citation.

## Learning Objectives
- Implement a full offline indexing pipeline (load → chunk → embed → store)
- Build an online query pipeline (embed → retrieve → rerank → generate)
- Add hallucination detection using NLI
- Measure quality with RAGAS metrics
- Handle edge cases: empty results, context overflow, rate limits

## Project Structure
```
p3_rag_pipeline/
├── src/
│   ├── chunker.py          # Text chunking strategies
│   ├── embedder.py         # Embedding generation with batching
│   ├── retriever.py        # Vector search + BM25 hybrid
│   ├── reranker.py         # Cross-encoder reranking
│   ├── generator.py        # LLM answer generation with citations
│   ├── evaluator.py        # RAGAS evaluation metrics
│   └── pipeline.py         # End-to-end RAG orchestration
├── tests/
│   ├── test_chunker.py
│   ├── test_embedder.py
│   ├── test_retriever.py
│   └── test_pipeline.py
├── sample_data/
│   └── bt_docs.txt         # Sample BT documentation for indexing
├── pyproject.toml
└── README.md
```

## Lab Exercises

### Lab 3.1: Implement Fixed-Size Chunking
Implement `RecursiveTextSplitter` with configurable chunk size and overlap. Test that semantic meaning is preserved at boundaries.

### Lab 3.2: Batch Embedding Generation
Implement async batch embedding that processes 100 texts per API call. Measure tokens/second vs. sequential baseline.

### Lab 3.3: Hybrid Search with RRF
Combine dense embedding search with BM25 sparse search using Reciprocal Rank Fusion. Compare Recall@10 vs. dense-only.

### Lab 3.4: Cross-Encoder Reranking
Add cross-encoder reranking after initial retrieval. Measure nDCG@5 improvement over bi-encoder alone.

### Lab 3.5: End-to-End Evaluation
Run RAGAS evaluation on 50 test queries. Target: faithfulness > 0.80, answer_relevancy > 0.75.

## Reference Solution
See `src/pipeline.py` for the complete reference implementation.

## Assessment Criteria
- [ ] All 5 labs completed
- [ ] pytest suite passes with >90% coverage
- [ ] RAGAS faithfulness score > 0.80 on sample dataset
- [ ] Handles empty retrieval gracefully (returns "I don't know")
- [ ] Token budget management prevents context overflow
