"""
Tests for Portfolio Project 1: LLM-Powered Log Analyzer
========================================================
Run with: uv run pytest tests/ -v

Test Strategy:
- Unit tests: test all logic that doesn't require API calls (using mocks)
- Integration tests: marked with @pytest.mark.integration (require real API keys)

The key principle: test behavior and data structures, not LLM output content.
"""
import json
import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path

# Add src to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from log_analyzer import (
    LogAnalyzer,
    FailureReport,
    ErrorEntry,
    chunk_log,
    format_report_terminal,
    get_llm,
)


# ══════════════════════════════════════════════════════════════════
# FIXTURES
# ══════════════════════════════════════════════════════════════════

@pytest.fixture
def sample_python_log():
    """A realistic Python pytest failure log."""
    return """
========================= test session starts ==========================
platform linux -- Python 3.11.9, pytest-8.0.0, pluggy-1.4.0
collected 10 items

tests/test_connection.py::test_bt_connect PASSED
tests/test_connection.py::test_bt_disconnect PASSED
tests/test_pairing.py::test_pair_device FAILED
tests/test_pairing.py::test_pair_multiple FAILED
tests/test_audio.py::test_audio_quality PASSED

FAILED tests/test_pairing.py::test_pair_device - AssertionError: Expected device state 'PAIRED', got 'CONNECTING'
FAILED tests/test_pairing.py::test_pair_multiple - TimeoutError: Device pairing timed out after 30s

Traceback (most recent call last):
  File "tests/test_pairing.py", line 42, in test_pair_device
    assert device.state == "PAIRED", f"Expected PAIRED, got {device.state}"
AssertionError: Expected device state 'PAIRED', got 'CONNECTING'

Traceback (most recent call last):
  File "tests/test_pairing.py", line 67, in test_pair_multiple
    result = bluetooth_manager.pair(device_list, timeout=30)
  File "src/bluetooth_manager.py", line 112, in pair
    raise TimeoutError(f"Device pairing timed out after {timeout}s")
TimeoutError: Device pairing timed out after 30s

========================== 2 failed, 3 passed ==========================
"""


@pytest.fixture
def sample_failure_report():
    """A pre-built FailureReport for testing formatters."""
    return FailureReport(
        summary="2 test failures detected in Bluetooth pairing module with timeout issues.",
        total_errors=2,
        critical_errors=0,
        errors=[
            ErrorEntry(
                error_type="AssertionError",
                severity="HIGH",
                component="bluetooth_pairing",
                line_number="42",
                error_message="Expected device state 'PAIRED', got 'CONNECTING'",
                stack_trace_summary="test_pair_device in tests/test_pairing.py"
            ),
            ErrorEntry(
                error_type="TimeoutError",
                severity="HIGH",
                component="bluetooth_manager",
                line_number="112",
                error_message="Device pairing timed out after 30s",
                stack_trace_summary="pair() in src/bluetooth_manager.py"
            )
        ],
        root_cause="Bluetooth pairing state machine not reaching PAIRED state before assertion; possible timing issue in async pairing flow.",
        suggested_fixes=[
            "Increase pairing timeout from 30s to 60s for test environment",
            "Add explicit wait for PAIRED state with polling instead of static timeout",
            "Check if bluetooth_manager.pair() properly awaits async pairing completion"
        ],
        affected_components=["bluetooth_pairing", "bluetooth_manager"],
        next_investigation_steps=[
            "Run test with -s flag to see real-time pairing state transitions",
            "Check if pairing timeout is environment-specific (CI vs local)",
            "Review async pairing flow in bluetooth_manager.py lines 100-120"
        ]
    )


# ══════════════════════════════════════════════════════════════════
# UNIT TESTS: DATA MODELS
# ══════════════════════════════════════════════════════════════════

class TestDataModels:
    """Tests for Pydantic data models."""

    def test_error_entry_required_fields(self):
        """ErrorEntry should require all mandatory fields."""
        entry = ErrorEntry(
            error_type="AssertionError",
            severity="HIGH",
            component="test_module",
            error_message="assertion failed"
        )
        assert entry.error_type == "AssertionError"
        assert entry.severity == "HIGH"
        assert entry.line_number is None  # Optional field defaults to None
        assert entry.stack_trace_summary is None

    def test_failure_report_model_dump(self, sample_failure_report):
        """FailureReport should serialize to dict correctly."""
        data = sample_failure_report.model_dump()
        assert isinstance(data, dict)
        assert "summary" in data
        assert "errors" in data
        assert len(data["errors"]) == 2
        assert data["total_errors"] == 2

    def test_failure_report_json_roundtrip(self, sample_failure_report):
        """FailureReport should survive JSON serialization/deserialization."""
        json_str = sample_failure_report.model_dump_json()
        restored = FailureReport.model_validate_json(json_str)
        assert restored.summary == sample_failure_report.summary
        assert restored.total_errors == sample_failure_report.total_errors
        assert len(restored.errors) == len(sample_failure_report.errors)

    def test_error_entry_all_severities(self):
        """Test that all severity values are accepted."""
        for severity in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
            entry = ErrorEntry(
                error_type="TestError",
                severity=severity,
                component="test",
                error_message="test"
            )
            assert entry.severity == severity


# ══════════════════════════════════════════════════════════════════
# UNIT TESTS: LOG CHUNKING
# ══════════════════════════════════════════════════════════════════

class TestChunkLog:
    """Tests for the chunk_log utility function."""

    def test_small_log_not_chunked(self):
        """Small logs should return as single chunk."""
        log = "ERROR: test failed\nTraceback: line 42"
        chunks = chunk_log(log, max_chars=1000)
        assert len(chunks) == 1
        assert chunks[0] == log

    def test_exact_boundary_not_chunked(self):
        """Log at exact max_chars boundary should not be chunked."""
        log = "a" * 1000
        chunks = chunk_log(log, max_chars=1000)
        assert len(chunks) == 1

    def test_large_log_returns_prioritized_content(self):
        """Large log should return prioritized error content."""
        # Create a large log with errors
        normal_lines = ["INFO: system running\n"] * 200
        error_lines = ["ERROR: critical failure\n"] * 10
        log = "".join(normal_lines + error_lines)
        
        chunks = chunk_log(log, max_chars=500)
        
        assert len(chunks) >= 1
        # The chunk should contain at least some error lines
        combined = " ".join(chunks)
        assert "ERROR" in combined

    def test_error_lines_prioritized(self):
        """Error lines should be included in chunked output."""
        lines = ["INFO line\n"] * 50 + ["ERROR: critical\n"] * 5 + ["INFO more\n"] * 50
        log = "".join(lines)
        
        chunks = chunk_log(log, max_chars=200)
        combined = " ".join(chunks)
        assert "ERROR: critical" in combined

    def test_empty_log(self):
        """Empty log should return as single empty chunk."""
        chunks = chunk_log("", max_chars=1000)
        assert len(chunks) == 1


# ══════════════════════════════════════════════════════════════════
# UNIT TESTS: JSON CLEANING
# ══════════════════════════════════════════════════════════════════

class TestJsonCleaning:
    """Tests for _clean_json_response method via LogAnalyzer."""

    def setup_method(self):
        """Create a LogAnalyzer with mocked LLM."""
        with patch("log_analyzer.get_llm") as mock_get_llm:
            mock_get_llm.return_value = MagicMock()
            self.analyzer = LogAnalyzer.__new__(LogAnalyzer)
            self.analyzer.llm = MagicMock()
            self.analyzer.provider = "gemini"

    def test_clean_markdown_fence(self):
        """Should remove ```json code fences."""
        raw = '```json\n{"key": "value"}\n```'
        cleaned = self.analyzer._clean_json_response(raw)
        assert cleaned == '{"key": "value"}'

    def test_clean_plain_fence(self):
        """Should remove plain ``` code fences."""
        raw = '```\n{"key": "value"}\n```'
        cleaned = self.analyzer._clean_json_response(raw)
        assert cleaned == '{"key": "value"}'

    def test_extract_json_from_text(self):
        """Should extract JSON from surrounding text."""
        raw = 'Here is the analysis: {"key": "value"} Thank you.'
        cleaned = self.analyzer._clean_json_response(raw)
        assert cleaned == '{"key": "value"}'

    def test_clean_already_valid_json(self):
        """Should not modify already valid JSON."""
        raw = '{"key": "value"}'
        cleaned = self.analyzer._clean_json_response(raw)
        assert cleaned == '{"key": "value"}'


# ══════════════════════════════════════════════════════════════════
# UNIT TESTS: REPORT FORMATTING
# ══════════════════════════════════════════════════════════════════

class TestReportFormatting:
    """Tests for terminal and HTML report formatters."""

    def test_format_terminal_contains_summary(self, sample_failure_report):
        """Terminal report should contain the summary."""
        output = format_report_terminal(sample_failure_report)
        assert sample_failure_report.summary in output

    def test_format_terminal_contains_root_cause(self, sample_failure_report):
        """Terminal report should contain root cause."""
        output = format_report_terminal(sample_failure_report)
        assert "ROOT CAUSE" in output

    def test_format_terminal_shows_error_count(self, sample_failure_report):
        """Terminal report should show error count."""
        output = format_report_terminal(sample_failure_report)
        assert str(sample_failure_report.total_errors) in output

    def test_format_terminal_shows_all_severity_types(self, sample_failure_report):
        """Terminal report should include severity markers."""
        output = format_report_terminal(sample_failure_report)
        assert "HIGH" in output  # At least one HIGH severity in sample

    def test_format_terminal_with_source(self, sample_failure_report):
        """Terminal report should include source when provided."""
        output = format_report_terminal(sample_failure_report, source="test.log")
        assert "test.log" in output


# ══════════════════════════════════════════════════════════════════
# UNIT TESTS: ANALYZER (MOCKED LLM)
# ══════════════════════════════════════════════════════════════════

class TestLogAnalyzerMocked:
    """Tests for LogAnalyzer using mocked LLM calls."""

    def _make_valid_json_response(self):
        """Create a valid JSON response for mocking."""
        return json.dumps({
            "summary": "2 errors found in test suite",
            "total_errors": 2,
            "critical_errors": 0,
            "errors": [
                {
                    "error_type": "AssertionError",
                    "severity": "HIGH",
                    "component": "test_module",
                    "line_number": "42",
                    "error_message": "assertion failed",
                    "stack_trace_summary": "test_something in test_file.py"
                }
            ],
            "root_cause": "Incorrect assertion in test",
            "suggested_fixes": ["Fix assertion condition"],
            "affected_components": ["test_module"],
            "next_investigation_steps": ["Review line 42"]
        })

    @patch("log_analyzer.get_llm")
    def test_analyze_returns_failure_report(self, mock_get_llm, sample_python_log):
        """analyze() should return a FailureReport instance."""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(
            content=self._make_valid_json_response()
        )
        mock_get_llm.return_value = mock_llm
        
        analyzer = LogAnalyzer(provider="gemini")
        report = analyzer.analyze(sample_python_log)
        
        assert isinstance(report, FailureReport)

    @patch("log_analyzer.get_llm")
    def test_analyze_calls_llm_once(self, mock_get_llm, sample_python_log):
        """Small log should result in exactly one LLM call."""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(
            content=self._make_valid_json_response()
        )
        mock_get_llm.return_value = mock_llm
        
        analyzer = LogAnalyzer(provider="gemini")
        analyzer.analyze(sample_python_log)
        
        # One call for the analysis
        assert mock_llm.invoke.call_count == 1

    @patch("log_analyzer.get_llm")
    def test_analyze_retries_on_invalid_json(self, mock_get_llm, sample_python_log):
        """Analyzer should retry when LLM returns invalid JSON."""
        mock_llm = MagicMock()
        # First call: invalid JSON; second call: valid JSON
        mock_llm.invoke.side_effect = [
            MagicMock(content="This is not JSON at all"),
            MagicMock(content=self._make_valid_json_response())
        ]
        mock_get_llm.return_value = mock_llm
        
        analyzer = LogAnalyzer(provider="gemini")
        report = analyzer.analyze(sample_python_log)
        
        # Should have retried and succeeded
        assert isinstance(report, FailureReport)
        assert mock_llm.invoke.call_count == 2

    @patch("log_analyzer.get_llm")
    def test_analyze_fallback_on_all_json_failures(self, mock_get_llm, sample_python_log):
        """Analyzer should return fallback report after 3 failed JSON attempts."""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(content="not json")
        mock_get_llm.return_value = mock_llm
        
        analyzer = LogAnalyzer(provider="gemini")
        report = analyzer.analyze(sample_python_log)
        
        # Should return a fallback report (not raise an exception)
        assert isinstance(report, FailureReport)
        # Fallback report has empty errors list
        assert isinstance(report.errors, list)

    @patch("log_analyzer.get_llm")
    def test_report_total_errors_field(self, mock_get_llm, sample_python_log):
        """Report should correctly populate total_errors from LLM response."""
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = MagicMock(
            content=self._make_valid_json_response()
        )
        mock_get_llm.return_value = mock_llm
        
        analyzer = LogAnalyzer(provider="gemini")
        report = analyzer.analyze(sample_python_log)
        
        assert report.total_errors == 2
        assert report.critical_errors == 0


# ══════════════════════════════════════════════════════════════════
# UNIT TESTS: PROVIDER FACTORY
# ══════════════════════════════════════════════════════════════════

class TestGetLLM:
    """Tests for the LLM provider factory."""

    def test_invalid_provider_raises_value_error(self):
        """get_llm() should raise ValueError for unknown providers."""
        with pytest.raises(ValueError, match="Unsupported provider"):
            get_llm("invalid_provider_xyz")

    @patch.dict("os.environ", {"GOOGLE_API_KEY": ""})
    def test_gemini_missing_key_raises(self):
        """get_llm('gemini') should raise ValueError if no API key."""
        with pytest.raises(ValueError, match="GOOGLE_API_KEY"):
            get_llm("gemini")

    @patch.dict("os.environ", {"GROQ_API_KEY": ""})
    def test_groq_missing_key_raises(self):
        """get_llm('groq') should raise ValueError if no API key."""
        with pytest.raises(ValueError, match="GROQ_API_KEY"):
            get_llm("groq")


# ══════════════════════════════════════════════════════════════════
# INTEGRATION TESTS (require real API calls)
# ══════════════════════════════════════════════════════════════════

@pytest.mark.integration
class TestLogAnalyzerIntegration:
    """
    Integration tests that make real API calls.
    Run with: pytest -m integration
    Requires: GOOGLE_API_KEY in .env
    These are slower (~5-15 seconds each) and cost API tokens.
    """

    def test_gemini_analyzes_simple_error(self):
        """Gemini should analyze a simple error log and return valid report."""
        from dotenv import load_dotenv
        load_dotenv()
        
        simple_log = (
            "ERROR in test_connection.py::test_connect line 25:\n"
            "AssertionError: Expected connection state CONNECTED, got DISCONNECTED\n"
            "Traceback:\n"
            "  File test_connection.py line 25 in test_connect\n"
            "    assert conn.state == 'CONNECTED'\n"
            "AssertionError\n"
        )
        analyzer = LogAnalyzer(provider="gemini")
        report = analyzer.analyze(simple_log)
        
        # Structural assertions — not content assertions
        assert isinstance(report, FailureReport)
        assert isinstance(report.summary, str)
        assert len(report.summary) > 10
        assert report.total_errors >= 1
        assert isinstance(report.suggested_fixes, list)
        assert len(report.suggested_fixes) >= 1
        assert isinstance(report.root_cause, str)
        assert len(report.root_cause) > 10

    def test_report_errors_are_valid_entries(self):
        """All errors in report should be valid ErrorEntry instances."""
        from dotenv import load_dotenv
        load_dotenv()
        
        log = "ERROR: NullPointerException at line 42 in DatabaseManager.connect()"
        analyzer = LogAnalyzer(provider="gemini")
        report = analyzer.analyze(log)
        
        for error in report.errors:
            assert isinstance(error, ErrorEntry)
            assert error.severity in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
            assert len(error.error_message) > 0
            assert len(error.component) > 0

    def test_critical_errors_counted_correctly(self):
        """Critical error count should be <= total error count."""
        from dotenv import load_dotenv
        load_dotenv()
        
        log = "CRITICAL: Database connection pool exhausted. All connections failed."
        analyzer = LogAnalyzer(provider="gemini")
        report = analyzer.analyze(log)
        
        assert report.critical_errors <= report.total_errors
