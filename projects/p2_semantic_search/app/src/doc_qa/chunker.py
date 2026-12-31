"""
Text chunker — splits Document objects into Chunk objects.

Why chunking matters:
  An embedding model has a fixed context window (typically 512–8192 tokens).
  If we embed an entire document as one vector, we lose the ability to pinpoint
  the specific passage that answers a query.  Chunking divides the document
  into overlapping windows so:
    1. Each chunk fits in the embedding model's context.
    2. Overlap prevents answers from being cut at chunk boundaries.
    3. Smaller chunks → more precise retrieval; larger chunks → more context.

This module implements four strategies:
  FIXED      – character-based windows with configurable overlap
  SENTENCE   – split on "." / "!" / "?" boundaries
  PARAGRAPH  – split on blank-line boundaries
  RECURSIVE  – try paragraph → sentence → fixed (like LangChain's splitter)

All strategies respect min_chunk_size to discard micro-fragments.
"""

from __future__ import annotations

import hashlib
import logging
import re

from doc_qa.models import Chunk, ChunkingConfig, ChunkMetadata, ChunkStrategy, Document

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Chunk ID generation
# ---------------------------------------------------------------------------


def _chunk_id(doc_id: str, index: int, text: str) -> str:
    """Deterministic 16-char chunk ID from doc_id + index + text hash."""
    h = hashlib.sha256(f"{doc_id}:{index}:{text[:64]}".encode()).hexdigest()
    return h[:16]


# ---------------------------------------------------------------------------
# Low-level splitters (return list[str])
# ---------------------------------------------------------------------------


def _split_fixed(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text into fixed-size character windows with overlap."""
    if len(text) <= chunk_size:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        if end == len(text):
            break
        start += chunk_size - overlap
    return chunks


def _split_sentence(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split on sentence boundaries, then merge small sentences into windows."""
    # Split on sentence-ending punctuation followed by whitespace
    sentence_pattern = re.compile(r"(?<=[.!?])\s+")
    sentences = sentence_pattern.split(text)
    sentences = [s.strip() for s in sentences if s.strip()]

    chunks: list[str] = []
    current_parts: list[str] = []
    current_len = 0

    for sent in sentences:
        sent_len = len(sent)
        if current_len + sent_len + 1 > chunk_size and current_parts:
            chunks.append(" ".join(current_parts))
            # Keep overlap sentences
            overlap_parts: list[str] = []
            overlap_len = 0
            for part in reversed(current_parts):
                if overlap_len + len(part) + 1 <= overlap:
                    overlap_parts.insert(0, part)
                    overlap_len += len(part) + 1
                else:
                    break
            current_parts = overlap_parts
            current_len = overlap_len
        current_parts.append(sent)
        current_len += sent_len + 1

    if current_parts:
        chunks.append(" ".join(current_parts))

    return chunks if chunks else [text]


def _split_paragraph(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split on blank lines, then merge paragraphs into chunk-sized windows."""
    paragraphs = re.split(r"\n\s*\n", text)
    paragraphs = [p.strip() for p in paragraphs if p.strip()]

    if not paragraphs:
        return [text]

    chunks: list[str] = []
    current_parts: list[str] = []
    current_len = 0

    for para in paragraphs:
        para_len = len(para)
        # If a single paragraph exceeds chunk_size, fall back to fixed split
        if para_len > chunk_size:
            if current_parts:
                chunks.append("\n\n".join(current_parts))
                current_parts = []
                current_len = 0
            chunks.extend(_split_fixed(para, chunk_size, overlap))
            continue

        if current_len + para_len + 2 > chunk_size and current_parts:
            chunks.append("\n\n".join(current_parts))
            # Overlap: keep last paragraph if it fits
            last = current_parts[-1]
            if len(last) <= overlap:
                current_parts = [last]
                current_len = len(last)
            else:
                current_parts = []
                current_len = 0

        current_parts.append(para)
        current_len += para_len + 2

    if current_parts:
        chunks.append("\n\n".join(current_parts))

    return chunks if chunks else [text]


def _split_recursive(
    text: str,
    chunk_size: int,
    overlap: int,
    separators: list[str] | None = None,
) -> list[str]:
    """Recursive character splitter (inspired by LangChain).

    Tries each separator in order.  If a split produces chunks that are still
    too large, recurses with the next separator.
    """
    if separators is None:
        separators = ["\n\n", "\n", ". ", " ", ""]

    if len(text) <= chunk_size:
        return [text]

    sep = separators[0]
    remaining_seps = separators[1:]

    if sep == "":
        # Base case: character split
        return _split_fixed(text, chunk_size, overlap)

    parts = text.split(sep)
    parts = [p for p in parts if p.strip()]

    chunks: list[str] = []
    current_parts: list[str] = []
    current_len = 0

    for part in parts:
        part_len = len(part)
        if current_len + part_len + len(sep) > chunk_size and current_parts:
            merged = sep.join(current_parts)
            if len(merged) > chunk_size and remaining_seps:
                chunks.extend(
                    _split_recursive(merged, chunk_size, overlap, remaining_seps)
                )
            else:
                chunks.append(merged)

            # Compute overlap
            overlap_parts: list[str] = []
            overlap_len = 0
            for p in reversed(current_parts):
                if overlap_len + len(p) + len(sep) <= overlap:
                    overlap_parts.insert(0, p)
                    overlap_len += len(p) + len(sep)
                else:
                    break
            current_parts = overlap_parts
            current_len = overlap_len

        current_parts.append(part)
        current_len += part_len + len(sep)

    if current_parts:
        merged = sep.join(current_parts)
        if len(merged) > chunk_size and remaining_seps:
            chunks.extend(
                _split_recursive(merged, chunk_size, overlap, remaining_seps)
            )
        else:
            chunks.append(merged)

    return chunks if chunks else [text]


# ---------------------------------------------------------------------------
# Public chunk() function
# ---------------------------------------------------------------------------


def chunk_document(document: Document, config: ChunkingConfig) -> list[Chunk]:
    """Split a Document into a list of Chunk objects using the given config.

    Args:
        document: The loaded Document to split.
        config:   ChunkingConfig controlling strategy, size, and overlap.

    Returns:
        Ordered list of Chunk objects, each with metadata linking back to the
        source document.
    """
    text = document.content
    strategy = config.strategy
    chunk_size = config.chunk_size
    overlap = config.chunk_overlap
    min_size = config.min_chunk_size

    logger.debug(
        "Chunking doc %s: strategy=%s size=%d overlap=%d",
        document.doc_id,
        strategy,
        chunk_size,
        overlap,
    )

    # Select splitter
    if strategy == ChunkStrategy.FIXED:
        raw_chunks = _split_fixed(text, chunk_size, overlap)
    elif strategy == ChunkStrategy.SENTENCE:
        raw_chunks = _split_sentence(text, chunk_size, overlap)
    elif strategy == ChunkStrategy.PARAGRAPH:
        raw_chunks = _split_paragraph(text, chunk_size, overlap)
    else:  # RECURSIVE (default)
        raw_chunks = _split_recursive(text, chunk_size, overlap)

    # Filter micro-fragments
    raw_chunks = [c.strip() for c in raw_chunks if len(c.strip()) >= min_size]

    if not raw_chunks:
        logger.warning(
            "Chunking produced no valid chunks for doc %s — using whole text",
            document.doc_id,
        )
        raw_chunks = [text]

    total = len(raw_chunks)

    # Build Chunk objects with metadata
    chunks: list[Chunk] = []
    char_cursor = 0

    for idx, chunk_text in enumerate(raw_chunks):
        # Approximate char_start by finding the text in the original
        try:
            char_start = document.content.index(chunk_text[:40], max(0, char_cursor - overlap))
        except ValueError:
            char_start = char_cursor

        char_end = char_start + len(chunk_text)
        char_cursor = char_end

        # Estimate page from character position
        page_hint = max(1, char_start // 3000 + 1) if document.metadata.page_count > 1 else 0

        meta = ChunkMetadata(
            source_doc_id=document.doc_id,
            source_path=document.metadata.source_path,
            document_type=document.metadata.document_type,
            chunk_index=idx,
            total_chunks=total,
            char_start=char_start,
            char_end=char_end,
            page_hint=page_hint,
        )

        chunks.append(
            Chunk(
                chunk_id=_chunk_id(document.doc_id, idx, chunk_text),
                text=chunk_text,
                metadata=meta,
            )
        )

    logger.info(
        "Chunked doc %s → %d chunks (strategy=%s, size=%d)",
        document.doc_id,
        total,
        strategy,
        chunk_size,
    )
    return chunks


def chunk_documents(
    documents: list[Document], config: ChunkingConfig
) -> list[Chunk]:
    """Chunk multiple documents and return a flat list of all chunks."""
    all_chunks: list[Chunk] = []
    for doc in documents:
        all_chunks.extend(chunk_document(doc, config))
    return all_chunks
