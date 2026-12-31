"""
Unit tests for the document loader module.

Tests:
  - TXT file loading (content, metadata, doc_id)
  - HTML file loading (text extraction, title extraction)
  - File not found error
  - Unsupported file type error
  - Empty file error
  - doc_id determinism (same file = same ID)
  - load_documents batch loading
"""

from __future__ import annotations

import pytest

from doc_qa.loader import load_document, load_documents, load_html, load_txt
from doc_qa.models import DocumentType


class TestTxtLoader:
    def test_loads_txt_file(self, tmp_txt_file):
        doc = load_document(tmp_txt_file)
        assert doc.content
        assert "RAG" in doc.content

    def test_document_type_is_txt(self, tmp_txt_file):
        doc = load_document(tmp_txt_file)
        assert doc.metadata.document_type == DocumentType.TXT

    def test_metadata_has_source_path(self, tmp_txt_file):
        doc = load_document(tmp_txt_file)
        assert str(tmp_txt_file) in doc.metadata.source_path

    def test_metadata_word_count_positive(self, tmp_txt_file):
        doc = load_document(tmp_txt_file)
        assert doc.metadata.word_count > 0

    def test_metadata_file_size_positive(self, tmp_txt_file):
        doc = load_document(tmp_txt_file)
        assert doc.metadata.file_size_bytes > 0

    def test_doc_id_is_12_chars_hex(self, tmp_txt_file):
        doc = load_document(tmp_txt_file)
        assert len(doc.doc_id) == 12
        # Must be valid hex
        int(doc.doc_id, 16)

    def test_doc_id_is_deterministic(self, tmp_txt_file):
        doc1 = load_document(tmp_txt_file)
        doc2 = load_document(tmp_txt_file)
        assert doc1.doc_id == doc2.doc_id

    def test_different_files_have_different_ids(self, tmp_path, sample_text):
        p1 = tmp_path / "a.txt"
        p2 = tmp_path / "b.txt"
        p1.write_text(sample_text, encoding="utf-8")
        p2.write_text(sample_text + " extra", encoding="utf-8")
        doc1 = load_document(p1)
        doc2 = load_document(p2)
        assert doc1.doc_id != doc2.doc_id

    def test_empty_txt_raises_value_error(self, tmp_path):
        empty = tmp_path / "empty.txt"
        empty.write_text("   \n  ", encoding="utf-8")
        with pytest.raises(ValueError, match="empty"):
            load_document(empty)


class TestHtmlLoader:
    def test_loads_html_file(self, tmp_html_file):
        doc = load_document(tmp_html_file)
        assert doc.content
        assert len(doc.content) > 10

    def test_document_type_is_html(self, tmp_html_file):
        doc = load_document(tmp_html_file)
        assert doc.metadata.document_type == DocumentType.HTML

    def test_strips_html_tags(self, tmp_html_file):
        doc = load_document(tmp_html_file)
        assert "<html>" not in doc.content
        assert "<p>" not in doc.content

    def test_extracts_title(self, tmp_html_file):
        doc = load_document(tmp_html_file)
        assert doc.metadata.title == "RAG Test Document"

    def test_extracts_body_text(self, tmp_html_file):
        doc = load_document(tmp_html_file)
        # Should contain text from the body
        assert "RAG" in doc.content or "retrieval" in doc.content.lower()

    def test_script_tags_stripped(self, tmp_path):
        html = """<html><body>
        <script>var x = 1;</script>
        <p>Visible text about embeddings.</p>
        </body></html>"""
        p = tmp_path / "script_test.html"
        p.write_text(html, encoding="utf-8")
        doc = load_document(p)
        assert "var x" not in doc.content
        assert "embeddings" in doc.content


class TestLoadDocumentDispatch:
    def test_file_not_found_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_document(tmp_path / "nonexistent.txt")

    def test_unsupported_extension_raises(self, tmp_path):
        p = tmp_path / "test.xyz"
        p.write_text("content", encoding="utf-8")
        with pytest.raises(ValueError, match="Unsupported"):
            load_document(p)

    def test_load_as_string_path(self, tmp_txt_file):
        doc = load_document(str(tmp_txt_file))
        assert doc.content


class TestLoadDocuments:
    def test_loads_multiple_files(self, tmp_path, sample_text):
        p1 = tmp_path / "a.txt"
        p2 = tmp_path / "b.txt"
        p1.write_text(sample_text, encoding="utf-8")
        p2.write_text("Different content about Python and testing.", encoding="utf-8")
        docs = load_documents([p1, p2])
        assert len(docs) == 2

    def test_skips_missing_files_without_crash(self, tmp_path, tmp_txt_file):
        missing = tmp_path / "nope.txt"
        docs = load_documents([tmp_txt_file, missing])
        assert len(docs) == 1  # Only the existing one

    def test_returns_empty_list_for_all_failures(self, tmp_path):
        docs = load_documents([tmp_path / "a.txt", tmp_path / "b.txt"])
        assert docs == []
