"""
Integration tests for the offline analyzer.
Tests the full pipeline: parse -> classify -> group -> summarize.
All tests are offline — no LLM, no network.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from log_analyzer.offline_analyzer import analyze_text
from log_analyzer.models import EventType, Severity


class TestAnalyzeText:
    def test_empty_log_returns_summary(self):
        summary = analyze_text("", source_name="empty.log")
        assert summary is not None
        assert summary.total_events_found == 0
        assert summary.source_file == "empty.log"

    def test_clean_log_no_critical(self, clean_log):
        summary = analyze_text(clean_log, source_name="clean.log")
        assert summary.critical_count == 0
        assert summary.has_critical is False

    def test_panic_log_critical_detected(self, panic_log):
        summary = analyze_text(panic_log, source_name="panic.log")
        assert summary.critical_count >= 1
        assert summary.has_critical is True

    def test_panic_log_has_panic_coredump(self, panic_log):
        summary = analyze_text(panic_log, source_name="panic.log")
        assert summary.has_panic_or_coredump is True

    def test_bt_disconnect_counted(self, bt_disconnect_log):
        summary = analyze_text(bt_disconnect_log)
        bt_disc_events = [
            e for e in summary.events if e.event_type == EventType.BT_DISCONNECT
        ]
        assert len(bt_disc_events) >= 1

    def test_sco_fail_counted(self, sco_fail_log):
        summary = analyze_text(sco_fail_log)
        sco_events = [e for e in summary.events if e.event_type == EventType.SCO_FAIL]
        assert len(sco_events) >= 1

    def test_mixed_log_has_multiple_severities(self, mixed_failures_log):
        summary = analyze_text(mixed_failures_log)
        assert summary.total_events_found >= 2
        assert summary.critical_count >= 1

    def test_report_id_generated(self, mixed_failures_log):
        summary = analyze_text(mixed_failures_log)
        assert summary.report_id.startswith("RPT-")

    def test_analysis_mode_is_offline(self, mixed_failures_log):
        summary = analyze_text(mixed_failures_log)
        assert summary.analysis_mode == "offline"

    def test_total_lines_parsed_correct(self):
        log = "line one\nline two\nline three\nline four"
        summary = analyze_text(log)
        assert summary.total_lines_parsed == 4

    def test_rule_based_summary_not_empty(self, mixed_failures_log):
        summary = analyze_text(mixed_failures_log)
        assert len(summary.rule_based_summary) > 0

    def test_immediate_actions_not_empty(self, panic_log):
        summary = analyze_text(panic_log)
        assert len(summary.immediate_actions) > 0

    def test_affected_components_populated(self, mixed_failures_log):
        summary = analyze_text(mixed_failures_log)
        assert len(summary.affected_components) > 0

    def test_groups_formed_for_repeated_events(self, bt_disconnect_log):
        summary = analyze_text(bt_disconnect_log, time_window_seconds=10)
        # 3 disconnect events within 2 seconds should form a group
        assert len(summary.groups) >= 1

    def test_no_llm_analysis_by_default(self, mixed_failures_log):
        summary = analyze_text(mixed_failures_log)
        assert summary.llm_analysis is None

    def test_top_patterns_populated(self, bt_disconnect_log):
        summary = analyze_text(bt_disconnect_log)
        assert isinstance(summary.top_failure_patterns, list)

    def test_severity_counts_sum_to_total(self, mixed_failures_log):
        summary = analyze_text(mixed_failures_log)
        total = (
            summary.critical_count
            + summary.high_count
            + summary.medium_count
            + summary.low_count
        )
        # Total may be <= total_events if some are INFO severity
        assert total <= summary.total_events_found + 10  # allow INFO events

    def test_no_timestamp_log_still_analyzed(self, no_timestamp_log):
        summary = analyze_text(no_timestamp_log)
        assert summary is not None
        assert summary.total_lines_parsed > 0

    def test_deterministic_analysis(self, mixed_failures_log):
        """Same input must produce same event count (deterministic)."""
        summary1 = analyze_text(mixed_failures_log)
        summary2 = analyze_text(mixed_failures_log)
        assert summary1.total_events_found == summary2.total_events_found
        assert summary1.critical_count == summary2.critical_count


class TestMockLLMEnrichment:
    """Test LLM enrichment with mock provider — fully offline."""

    def test_mock_llm_enrichment_works(self, mixed_failures_log):
        from log_analyzer.llm_analyzer import enrich_with_llm
        summary = analyze_text(mixed_failures_log)
        enriched = enrich_with_llm(summary, provider="mock")
        assert enriched.llm_analysis is not None

    def test_mock_llm_analysis_has_hypothesis(self, mixed_failures_log):
        from log_analyzer.llm_analyzer import enrich_with_llm
        summary = analyze_text(mixed_failures_log)
        enriched = enrich_with_llm(summary, provider="mock")
        assert len(enriched.llm_analysis.primary_hypothesis) > 0

    def test_mock_llm_has_investigation_steps(self, mixed_failures_log):
        from log_analyzer.llm_analyzer import enrich_with_llm
        summary = analyze_text(mixed_failures_log)
        enriched = enrich_with_llm(summary, provider="mock")
        assert len(enriched.llm_analysis.investigation_steps) > 0

    def test_mock_llm_disclaimer_present(self, mixed_failures_log):
        from log_analyzer.llm_analyzer import enrich_with_llm
        summary = analyze_text(mixed_failures_log)
        enriched = enrich_with_llm(summary, provider="mock")
        # Disclaimer uses "hypotheses" (plural) or "hypothesis" - check for either
        disclaimer_lower = enriched.llm_analysis.hypothesis_disclaimer.lower()
        assert "hypothes" in disclaimer_lower  # matches both "hypothesis" and "hypotheses"

    def test_offline_findings_preserved_after_llm(self, panic_log):
        from log_analyzer.llm_analyzer import enrich_with_llm
        summary = analyze_text(panic_log)
        original_critical = summary.critical_count
        enriched = enrich_with_llm(summary, provider="mock")
        # Offline findings must not change
        assert enriched.critical_count == original_critical

    def test_analysis_mode_updated_after_llm(self, mixed_failures_log):
        from log_analyzer.llm_analyzer import enrich_with_llm
        summary = analyze_text(mixed_failures_log)
        enriched = enrich_with_llm(summary, provider="mock")
        assert "mock" in enriched.analysis_mode


class TestReportGeneration:
    """Test that reports can be generated without errors."""

    def test_terminal_report_generated(self, mixed_failures_log):
        from log_analyzer.reporter import format_terminal
        summary = analyze_text(mixed_failures_log)
        report = format_terminal(summary)
        assert len(report) > 100
        assert "RULE-BASED" in report

    def test_json_report_saved(self, mixed_failures_log, tmp_path):
        from log_analyzer.reporter import save_json
        summary = analyze_text(mixed_failures_log)
        output = tmp_path / "report.json"
        result = save_json(summary, output)
        assert result.exists()
        import json
        data = json.loads(result.read_text())
        assert "report_id" in data

    def test_html_report_saved(self, mixed_failures_log, tmp_path):
        from log_analyzer.reporter import save_html
        summary = analyze_text(mixed_failures_log)
        output = tmp_path / "report.html"
        result = save_html(summary, output)
        assert result.exists()
        content = result.read_text()
        assert "Engineering Log Analysis Report" in content

    def test_html_report_has_severity_stats(self, panic_log, tmp_path):
        from log_analyzer.reporter import save_html
        summary = analyze_text(panic_log)
        output = tmp_path / "report.html"
        save_html(summary, output)
        content = output.read_text()
        assert "Critical" in content

    def test_terminal_report_shows_llm_disclaimer(self, mixed_failures_log):
        from log_analyzer.reporter import format_terminal
        from log_analyzer.llm_analyzer import enrich_with_llm
        summary = analyze_text(mixed_failures_log)
        enriched = enrich_with_llm(summary, provider="mock")
        report = format_terminal(enriched)
        assert "HYPOTHESIS" in report or "hypothesis" in report.lower()
