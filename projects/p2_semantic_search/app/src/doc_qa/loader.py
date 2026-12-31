"""
Document loader — ingests PDF, TXT, and HTML files into Document objects.

Design decisions:
  - Each loader is a pure function: path-in, Document-out.
  - PDF loading uses PyMuPDF (fitz) if available, otherwise falls back to
    pdfplumber, then to a stub that raises a helpful error.
  - HTML is loaded with the stdlib html.parser — no external dependencies.
  - All loaders preserve metadata: file size, word count, estimated page count.
  - doc_id is a 12-char hex prefix of the SHA-256 of the file content so
    re-indexing the same file always produces the same ID.
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
from html.parser import HTMLParser
from pathlib import Path

from doc_qa.models import Document, DocumentMetadata, DocumentType

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Internal HTML stripper
# ---------------------------------------------------------------------------


class _HTMLTextExtractor(HTMLParser):
    """Minimal HTML → plain text converter using stdlib only."""

    SKIP_TAGS = {"script", "style", "head", "meta", "link", "noscript"}

    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []
        self._skip_depth: int = 0
        self._title: str = ""
        self._in_title: bool = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
        if tag == "title":
            self._in_title = True
        if tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "h5", "br", "tr"):
            self._parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
        if tag == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._in_title:
            self._title += data
        self._parts.append(data)

    def get_text(self) -> str:
        raw = "".join(self._parts)
        # Collapse multiple blank lines
        return re.sub(r"\n{3,}", "\n\n", raw).strip()

    def get_title(self) -> str:
        return self._title.strip()


# ---------------------------------------------------------------------------
# ID generation
# ---------------------------------------------------------------------------


def _make_doc_id(content: bytes) -> str:
    """Return a 12-char hex prefix of SHA-256 of the raw file bytes."""
    return hashlib.sha256(content).hexdigest()[:12]


# ---------------------------------------------------------------------------
# Individual loaders
# ---------------------------------------------------------------------------


def load_txt(path: Path) -> Document:
    """Load a plain-text file."""
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace").strip()
    if not text:
        raise ValueError(f"TXT file is empty: {path}")

    metadata = DocumentMetadata(
        source_path=str(path),
        document_type=DocumentType.TXT,
        title=path.stem,
        file_size_bytes=len(raw),
        word_count=len(text.split()),
        page_count=max(1, len(text) // 3000),  # rough page estimate
    )
    return Document(doc_id=_make_doc_id(raw), content=text, metadata=metadata)


def load_html(path: Path) -> Document:
    """Load an HTML file and extract plain text."""
    raw = path.read_bytes()
    html_str = raw.decode("utf-8", errors="replace")

    extractor = _HTMLTextExtractor()
    extractor.feed(html_str)
    text = extractor.get_text()
    title = extractor.get_title() or path.stem

    if not text:
        raise ValueError(f"HTML file yielded no text: {path}")

    metadata = DocumentMetadata(
        source_path=str(path),
        document_type=DocumentType.HTML,
        title=title,
        file_size_bytes=len(raw),
        word_count=len(text.split()),
        page_count=max(1, len(text) // 3000),
    )
    return Document(doc_id=_make_doc_id(raw), content=text, metadata=metadata)


def load_pdf(path: Path) -> Document:
    """Load a PDF file.  Tries PyMuPDF, then pdfplumber, then raises."""
    raw = path.read_bytes()
    text = ""
    page_count = 0

    # Attempt 1: PyMuPDF (fitz)
    try:
        import fitz  # type: ignore

        with fitz.open(str(path)) as doc:
            page_count = doc.page_count
            pages = [doc[i].get_text() for i in range(page_count)]
            text = "\n\n".join(pages)
        logger.debug("PDF loaded via PyMuPDF: %s (%d pages)", path, page_count)
    except ImportError:
        logger.debug("PyMuPDF not available, trying pdfplumber")
        # Attempt 2: pdfplumber
        try:
            import pdfplumber  # type: ignore

            with pdfplumber.open(str(path)) as pdf:
                page_count = len(pdf.pages)
                pages = [
                    p.extract_text() or "" for p in pdf.pages
                ]
                text = "\n\n".join(pages)
            logger.debug("PDF loaded via pdfplumber: %s (%d pages)", path, page_count)
        except ImportError:
            raise ImportError(
                "No PDF library found. Install one of: "
                "PyMuPDF (pip install pymupdf) or "
                "pdfplumber (pip install pdfplumber)"
            )

    text = text.strip()
    if not text:
        raise ValueError(f"PDF yielded no text (may be scanned/image-only): {path}")

    metadata = DocumentMetadata(
        source_path=str(path),
        document_type=DocumentType.PDF,
        title=path.stem,
        file_size_bytes=len(raw),
        word_count=len(text.split()),
        page_count=page_count,
    )
    return Document(doc_id=_make_doc_id(raw), content=text, metadata=metadata)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------


def load_document(path: str | Path) -> Document:
    """Load any supported document type, dispatching by file extension.

    Args:
        path: Path to the document (PDF, TXT, or HTML).

    Returns:
        A validated :class:`Document` object.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file type is unsupported or file is empty.
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Document not found: {p}")

    suffix = p.suffix.lower().lstrip(".")
    logger.info("Loading %s document: %s", suffix.upper(), p)

    dispatch = {
        "txt": load_txt,
        "text": load_txt,
        "html": load_html,
        "htm": load_html,
        "pdf": load_pdf,
    }

    loader_fn = dispatch.get(suffix)
    if loader_fn is None:
        raise ValueError(
            f"Unsupported document type: .{suffix}. "
            f"Supported: {list(dispatch.keys())}"
        )

    doc = loader_fn(p)
    logger.info(
        "Loaded: %s (%d words, %d pages)",
        p.name,
        doc.metadata.word_count,
        doc.metadata.page_count,
    )
    return doc


def load_documents(paths: list[str | Path]) -> list[Document]:
    """Load multiple documents, logging errors without stopping.

    Documents that fail to load are skipped and an error is logged.
    """
    documents: list[Document] = []
    for path in paths:
        try:
            documents.append(load_document(path))
        except Exception as exc:
            logger.error("Failed to load %s: %s", path, exc)
    return documents


def get_file_size(path: str | Path) -> int:
    """Return file size in bytes, 0 if not found."""
    try:
        return os.path.getsize(path)
    except OSError:
        return 0
