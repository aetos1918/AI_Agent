"""
Unit tests for log parser.
Tests cover: timestamp formats, log level extraction, fallback parsing.
All tests use synthetic data — no network or file I/O required.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from log_analyzer.parser import parse_lines, _parse_line


class TestParseLines:
    """Tests for parse_lines() public API."""

    def test_empty_text_returns_empty_list(self):
        result = parse_lines("")
        assert result == []

    def test_whitespace_only_returns_empty_list(self):
        result = parse_lines("   \n   \n   ")
        assert result == []

    def test_single_line_returns_one_logline(self):
        lines = parse_lines("2024-01-15 10:00:00.001  E  bt_hci  : disconnect event")
        assert len(lines) == 1

    def test_line_numbers_start_at_one(self):
        text = "line one\nline two\nline three"
        lines = parse_lines(text)
        assert lines[0].line_number == 1
        assert lines[1].line_number == 2
        assert lines[2].line_number == 3

    def test_logcat_timestamp_parsed(self):
        text = "2024-01-15 10:23:43.001  E  bt_hci  : disconnect event"
        lines = parse_lines(text)
        assert len(lines) == 1
        line = lines[0]
        assert line.timestamp is not None
        assert line.timestamp.year == 2024
        assert line.timestamp.month == 1
        assert line.timestamp.day == 15

    def test_logcat_level_extracted(self):
        text = "2024-01-15 10:23:43.001  E  bt_hci  : error message"
        lines = parse_lines(text)
        assert lines[0].level == "ERROR"

    def test_logcat_info_level(self):
        text = "2024-01-15 10:23:43.001  I  bt_hci  : info message"
        lines = parse_lines(text)
        assert lines[0].level == "INFO"

    def test_logcat_component_extracted(self):
        text = "2024-01-15 10:23:43.001  E  bt_sco  : sco failed"
        lines = parse_lines(text)
        assert lines[0].component == "bt_sco"

    def test_fallback_line_stores_raw_text(self):
        raw = "completely unstructured log line without pattern"
        lines = parse_lines(raw)
        assert len(lines) == 1
        assert lines[0].raw_text == raw

    def test_simple_error_prefix_parsed(self):
        text = "ERROR: BT disconnect detected"
        lines = parse_lines(text)
        assert len(lines) == 1
        assert lines[0].level == "ERROR"

    def test_simple_panic_prefix_parsed(self):
        text = "PANIC: null pointer dereference"
        lines = parse_lines(text)
        assert len(lines) == 1

    def test_multiple_lines_all_parsed(self):
        text = "\n".join([
            "2024-01-15 10:00:01.000  E  bt_hci  : error one",
            "2024-01-15 10:00:02.000  E  bt_sco  : error two",
            "2024-01-15 10:00:03.000  E  firmware: error three",
        ])
        lines = parse_lines(text)
        assert len(lines) == 3

    def test_python_logging_format_parsed(self):
        text = "2024-01-15 10:00:01,123 - bt_stack - ERROR - Connection failed"
        lines = parse_lines(text)
        assert len(lines) == 1
        assert lines[0].level == "ERROR"

    def test_no_lines_lost_for_mixed_formats(self):
        text = "\n".join([
            "2024-01-15 10:00:01.000  E  bt_hci  : structured line",
            "unstructured fallback line",
            "PANIC: firmware fault",
            "another unstructured line",
        ])
        lines = parse_lines(text)
        assert len(lines) == 4  # No lines lost
