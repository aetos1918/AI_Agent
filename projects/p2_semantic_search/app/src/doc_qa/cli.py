"""
Command-line interface for the Document Q&A RAG application.

Usage examples:

  # Run interactive demo (no documents needed, offline)
  python -m doc_qa.cli --demo

  # Index a document and ask a question
  python -m doc_qa.cli --file data/sample_ai.txt --question "What is RAG?"

  # Index with custom chunk size
  python -m doc_qa.cli --file data/sample_ai.txt --question "What is RAG?" \
      --chunk-size 256 --chunk-overlap 32

  # Use Gemini (requires GEMINI_API_KEY)
  python -m doc_qa.cli --file data/sample_ai.txt --question "Explain embeddings" \
      --provider gemini

  # Show retrieval diagnostics
  python -m doc_qa.cli --file data/sample_ai.txt --question "What is RAG?" \
      --diagnostics

  # Interactive Q&A session
  python -m doc_qa.cli --file data/sample_ai.txt --interactive

  # List indexed documents
  python -m doc_qa.cli --list-docs

  # Reindex a document
  python -m doc_qa.cli --file data/sample_ai.txt --reindex

  # Clear the entire index
  python -m doc_qa.cli --clear-index
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from doc_qa.models import ChunkingConfig, ChunkStrategy, EmbeddingProvider, LLMProvider
from doc_qa.pipeline import RAGPipeline


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        level=level,
    )


def _build_pipeline(args: argparse.Namespace) -> RAGPipeline:
    """Create a RAGPipeline from CLI arguments."""
    # Map provider name to enum
    provider_map = {
        "mock": (EmbeddingProvider.MOCK, LLMProvider.MOCK),
        "gemini": (EmbeddingProvider.GEMINI, LLMProvider.GEMINI),
        "groq": (EmbeddingProvider.MOCK, LLMProvider.GROQ),  # use mock embeddings with Groq LLM
        "openai": (EmbeddingProvider.OPENAI, LLMProvider.OPENAI),
        "sentence_transformers": (EmbeddingProvider.SENTENCE_TRANSFORMERS, LLMProvider.MOCK),
    }
    provider = getattr(args, "provider", "mock") or "mock"
    embed_provider, llm_provider = provider_map.get(provider, (EmbeddingProvider.MOCK, LLMProvider.MOCK))

    chunking_config = ChunkingConfig(
        strategy=ChunkStrategy(getattr(args, "chunk_strategy", "recursive") or "recursive"),
        chunk_size=getattr(args, "chunk_size", 512) or 512,
        chunk_overlap=getattr(args, "chunk_overlap", 64) or 64,
    )

    return RAGPipeline(
        embedding_provider=embed_provider,
        llm_provider=llm_provider,
        chunking_config=chunking_config,
        persist_dir=getattr(args, "db_dir", ".chroma_db") or ".chroma_db",
        top_k=getattr(args, "top_k", 5) or 5,
    )


# ---------------------------------------------------------------------------
# Demo mode — no documents required
# ---------------------------------------------------------------------------

DEMO_CONTENT = """
Retrieval-Augmented Generation (RAG) is an AI architecture that combines a
retrieval system with a language model to answer questions based on documents.

RAG works in two stages. First, an indexing stage converts documents into
embeddings (numerical vectors) and stores them in a vector database. Second,
a retrieval stage takes a user query, embeds it, and finds the most similar
document chunks using cosine similarity.

Embeddings are dense vector representations of text. Similar texts have
high cosine similarity. The embedding model learns to map semantically similar
sentences to nearby points in a high-dimensional vector space.

ChromaDB is an open-source vector database optimised for similarity search.
It supports in-process operation (no server needed) and persistent storage.

Chunking is the process of splitting documents into smaller text segments
before embedding. Chunk size affects retrieval quality. Smaller chunks give
more precise retrieval but less context. Larger chunks give more context
but may include irrelevant information.

A typical RAG pipeline has these stages:
1. Document loading: extract text from PDF, TXT, or HTML files.
2. Chunking: split text into overlapping windows.
3. Embedding: convert chunks to vectors using an embedding model.
4. Indexing: store vectors in ChromaDB with metadata.
5. Retrieval: embed the query and find top-k similar chunks.
6. Generation: use the retrieved chunks as context to generate an answer.

Source citations allow users to verify that answers are grounded in the
actual document content. Good RAG systems always show which passages
were used to generate each answer.
"""

DEMO_QUESTIONS = [
    "What is RAG?",
    "How does chunking affect retrieval quality?",
    "What is ChromaDB used for?",
    "What is an embedding?",
    "What question does not appear in the document?",
]


def run_demo(args: argparse.Namespace) -> None:
    """Run a self-contained demo that indexes synthetic content."""
    import tempfile

    print("\n" + "=" * 60)
    print("  Document Q&A RAG — Offline Demo")
    print("=" * 60)
    print("Creating temporary document with AI/RAG content...")

    pipeline = _build_pipeline(args)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".txt", delete=False, prefix="doc_qa_demo_"
    ) as f:
        f.write(DEMO_CONTENT)
        tmp_path = f.name

    try:
        stats = pipeline.index(tmp_path)
        print(f"\n✅ Indexed: {stats.chunks_created} chunks, "
              f"{stats.embeddings_generated} embeddings in {stats.indexing_time_ms:.0f}ms\n")

        for question in DEMO_QUESTIONS:
            result = pipeline.ask(question, return_diagnostics=True)
            print(result.display())
            print()

    finally:
        Path(tmp_path).unlink(missing_ok=True)
        pipeline.clear_index()


# ---------------------------------------------------------------------------
# Interactive session
# ---------------------------------------------------------------------------


def run_interactive(pipeline: RAGPipeline, show_diagnostics: bool) -> None:
    """Run an interactive Q&A loop."""
    print("\n" + "=" * 60)
    print("  Interactive Q&A Session")
    print("  Type your question. Enter 'quit' or 'exit' to stop.")
    print("=" * 60)

    indexed = pipeline.list_indexed_documents()
    if indexed:
        print(f"Indexed sources: {len(indexed)} document(s)")
        for src in indexed:
            print(f"  - {Path(src).name}")
    else:
        print("⚠️  No documents indexed. Use --file to index a document first.")
        return

    print()
    while True:
        try:
            question = input("Q: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if question.lower() in ("quit", "exit", "q"):
            print("Exiting.")
            break

        if not question:
            continue

        result = pipeline.ask(question, return_diagnostics=show_diagnostics)
        print(result.display())
        if show_diagnostics and result.diagnostics:
            print("\n--- Retrieval Diagnostics ---")
            print(result.diagnostics.summary())
            print()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m doc_qa.cli",
        description="Document Q&A RAG Application",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Actions
    action_group = p.add_mutually_exclusive_group()
    action_group.add_argument("--demo", action="store_true", help="Run offline demo")
    action_group.add_argument("--interactive", action="store_true", help="Interactive Q&A session")
    action_group.add_argument("--list-docs", action="store_true", help="List indexed documents")
    action_group.add_argument("--clear-index", action="store_true", help="Clear the vector index")

    # Document
    p.add_argument("--file", metavar="PATH", help="Document to index (PDF, TXT, HTML)")
    p.add_argument("--files", nargs="+", metavar="PATH", help="Multiple documents to index")
    p.add_argument("--question", "-q", metavar="QUESTION", help="Question to ask")
    p.add_argument("--reindex", action="store_true", help="Force re-indexing if already indexed")

    # Pipeline configuration
    p.add_argument(
        "--provider",
        choices=["mock", "gemini", "groq", "openai", "sentence_transformers"],
        default="mock",
        help="LLM/embedding provider (default: mock — no API key needed)",
    )
    p.add_argument("--chunk-size", type=int, default=512, help="Chunk size in characters (default: 512)")
    p.add_argument("--chunk-overlap", type=int, default=64, help="Chunk overlap in characters (default: 64)")
    p.add_argument(
        "--chunk-strategy",
        choices=["fixed", "sentence", "paragraph", "recursive"],
        default="recursive",
        help="Chunking strategy (default: recursive)",
    )
    p.add_argument("--top-k", type=int, default=5, help="Number of chunks to retrieve (default: 5)")
    p.add_argument("--db-dir", default=".chroma_db", help="ChromaDB persist directory")

    # Output
    p.add_argument("--diagnostics", action="store_true", help="Show retrieval diagnostics")
    p.add_argument("--verbose", "-v", action="store_true", help="Enable verbose logging")

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    _setup_logging(args.verbose)

    # --- Demo mode ---
    if args.demo:
        run_demo(args)
        return 0

    pipeline = _build_pipeline(args)

    # --- Clear index ---
    if args.clear_index:
        pipeline.clear_index()
        print("Index cleared.")
        return 0

    # --- List docs ---
    if args.list_docs:
        docs = pipeline.list_indexed_documents()
        if docs:
            print(f"Indexed documents ({len(docs)}):")
            for doc in docs:
                print(f"  - {doc}")
        else:
            print("No documents indexed.")
        return 0

    # --- Index documents ---
    files_to_index: list[str] = []
    if args.file:
        files_to_index.append(args.file)
    if args.files:
        files_to_index.extend(args.files)

    if files_to_index:
        for f in files_to_index:
            path = Path(f)
            if not path.exists():
                print(f"Error: file not found: {f}", file=sys.stderr)
                return 1

            print(f"Indexing {path.name}...")
            stats = pipeline.index(f, reindex=args.reindex)
            print(stats.summary())
            if stats.errors:
                for err in stats.errors:
                    print(f"  Error: {err}", file=sys.stderr)

    # --- Interactive mode ---
    if args.interactive:
        run_interactive(pipeline, args.diagnostics)
        return 0

    # --- Single question ---
    if args.question:
        if pipeline.index_size() == 0:
            print("Error: no documents indexed. Use --file to index a document first.", file=sys.stderr)
            return 1

        result = pipeline.ask(args.question, return_diagnostics=args.diagnostics)
        print(result.display())

        if args.diagnostics and result.diagnostics:
            print("\n--- Retrieval Diagnostics ---")
            print(result.diagnostics.summary())

        return 0

    # --- No action ---
    if not files_to_index:
        parser.print_help()
        return 0

    # Indexed some docs, no question — show status
    print(f"\nIndex contains {pipeline.index_size()} chunks.")
    print("Use --question to ask a question, or --interactive for a session.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
