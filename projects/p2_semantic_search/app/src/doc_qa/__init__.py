"""
Document Q&A RAG Application
=============================
A complete Retrieval-Augmented Generation (RAG) pipeline for document question answering.

Modules:
    models    - Pydantic data models for the entire pipeline
    loader    - PDF, TXT, and HTML document loading with metadata
    chunker   - Configurable text chunking strategies
    embedder  - Embedding generation (offline mock + online providers)
    vectorstore - ChromaDB vector storage and persistence
    retriever   - Semantic retrieval with diagnostics
    generator   - Answer generation (offline mock + LLM providers)
    pipeline    - Full end-to-end RAG pipeline
    cli         - Command-line interface

Usage (offline, no API key):
    python -m doc_qa.cli --demo
    python -m doc_qa.cli --file data/sample_ai.txt --question "What is RAG?"

Usage (online, with Gemini API):
    python -m doc_qa.cli --file data/sample_ai.txt --question "What is RAG?" --provider gemini
"""

from doc_qa.models import (
    Document,
    Chunk,
    SearchResult,
    QAResult,
    IndexingStats,
    RetrievalDiagnostics,
)
from doc_qa.pipeline import RAGPipeline

__version__ = "1.0.0"
__all__ = [
    "Document",
    "Chunk",
    "SearchResult",
    "QAResult",
    "IndexingStats",
    "RetrievalDiagnostics",
    "RAGPipeline",
]
