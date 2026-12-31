# Document Q&A RAG Application

Part of the **AI Engineering Masterclass** — Portfolio Project P2.

A complete Retrieval-Augmented Generation (RAG) pipeline that imports PDF, TXT, and HTML documents; generates embeddings; stores vectors in ChromaDB; retrieves semantically relevant passages; and generates cited answers — **works fully offline with no API key**.

## Quick Start (Offline — No API Key)

```bash
cd projects/p2_semantic_search/app

# Create virtual environment
uv venv && source .venv/bin/activate   # Linux/WSL2
# or: .venv\Scripts\activate            # Windows

# Install core dependencies
uv pip install pydantic python-dotenv chromadb

# Run offline demo (indexes synthetic content, asks 5 questions)
python -m doc_qa.cli --demo

# Index a document and ask a question
python -m doc_qa.cli --file data/sample_ai.txt --question "What is RAG?"

# Interactive Q&A session
python -m doc_qa.cli --file data/sample_ai.txt --interactive

# Show retrieval diagnostics
python -m doc_qa.cli --file data/sample_ai.txt \
  --question "What is an embedding?" --diagnostics

# Run all tests
uv pip install pytest
python -m pytest tests/ -v
```

## Online Mode (Optional API Keys)

```bash
# Copy .env.example to .env and add your key
cp .env.example .env
# Edit .env: GEMINI_API_KEY=AIza...

# Use Gemini (free API key from https://aistudio.google.com)
python -m doc_qa.cli --file data/sample_ai.txt \
  --question "Explain RAG" --provider gemini

# Use Groq (free API key from https://console.groq.com)
python -m doc_qa.cli --file data/sample_ai.txt \
  --question "Explain RAG" --provider groq
```

## Features

- **Document Loading**: PDF, TXT, HTML with metadata preservation
- **4 Chunking Strategies**: fixed, sentence, paragraph, recursive
- **Configurable**: chunk size, overlap, top-k retrieval
- **Embedding Providers**: MOCK (offline), Gemini, OpenAI, sentence-transformers
- **LLM Providers**: MOCK (offline), Gemini, Groq, OpenAI
- **ChromaDB**: persistent vector storage, no server required
- **Retrieval Diagnostics**: score distributions, timing, index size
- **Source Citations**: every answer shows exact source passages with scores
- **86 Tests**: all offline, deterministic, no API calls

## Project Structure

```
app/
├── src/doc_qa/
│   ├── __init__.py        # Package exports
│   ├── models.py          # Pydantic data models
│   ├── loader.py          # Document loading (PDF/TXT/HTML)
│   ├── chunker.py         # 4 chunking strategies
│   ├── embedder.py        # Mock + real embedding providers
│   ├── vectorstore.py     # ChromaDB vector storage
│   ├── generator.py       # Mock + real LLM answer generation
│   ├── pipeline.py        # End-to-end RAGPipeline
│   └── cli.py             # Command-line interface
├── tests/
│   ├── conftest.py        # Shared pytest fixtures
│   ├── test_loader.py     # 22 loader tests
│   ├── test_chunker.py    # 29 chunker tests
│   └── test_embedder_pipeline.py  # 35 integration tests
├── data/
│   └── sample_ai.txt      # Sample AI/RAG document
├── pyproject.toml
└── .env.example
```

## CLI Reference

```
python -m doc_qa.cli [OPTIONS]

Actions (mutually exclusive):
  --demo              Run offline demo with synthetic content
  --interactive       Interactive Q&A session
  --list-docs         List indexed documents
  --clear-index       Clear the vector index

Document:
  --file PATH         Document to index (PDF, TXT, HTML)
  --files PATH...     Multiple documents
  --question/-q TEXT  Question to ask
  --reindex           Force re-index existing document

Pipeline:
  --provider {mock,gemini,groq,openai,sentence_transformers}
  --chunk-size INT    Chunk size in characters (default: 512)
  --chunk-overlap INT Overlap in characters (default: 64)
  --chunk-strategy {fixed,sentence,paragraph,recursive}
  --top-k INT         Number of chunks to retrieve (default: 5)
  --db-dir PATH       ChromaDB persist directory

Output:
  --diagnostics       Show retrieval diagnostics
  --verbose/-v        Enable verbose logging
```

## API Usage

```python
import sys
sys.path.insert(0, 'src')

from doc_qa.pipeline import RAGPipeline
from doc_qa.models import ChunkingConfig, EmbeddingProvider, LLMProvider

# Fully offline
pipeline = RAGPipeline(
    embedding_provider=EmbeddingProvider.MOCK,
    llm_provider=LLMProvider.MOCK,
    chunking_config=ChunkingConfig(chunk_size=512, chunk_overlap=64),
    persist_dir=".chroma_db",
    top_k=5,
)

# Index a document
stats = pipeline.index("data/sample_ai.txt")
print(stats.summary())

# Ask a question
result = pipeline.ask("What is RAG?", return_diagnostics=True)
print(result.display())
print(result.diagnostics.summary())

# Retrieve without generation
results, diag = pipeline.retrieve("embeddings", top_k=3)
for r in results:
    print(f"score={r.score:.3f} | {r.chunk.text[:80]}")
```

## Running Tests

```bash
# Install test dependencies
uv pip install pytest pytest-cov

# Run all tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=doc_qa --cov-report=term-missing

# Run specific test file
python -m pytest tests/test_loader.py -v

# Run tests matching pattern
python -m pytest tests/ -k "test_index" -v
```

## Learning Resources

This project is part of the AI Engineering Masterclass. The full educational workbook is at:
`projects/p2_semantic_search/README.html`

Includes: Architecture docs, 8 guided labs, exercises, solutions, debugging guide, testing strategy, and 25 interview Q&As.
