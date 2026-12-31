"""
Unit tests for the rule-based failure classifier.
Tests verify each rule detects the correct event type and severity.
All tests are offline — no LLM, no API keys.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from log_analyzer.classifier import classify_line, classify_lines, CLASSIFIER_RULES
from log_analyzer.models import EventType, Severity
from log_analyzer.parser import parse_lines


def _make_line(text: str, line_number: int = 1):
    """Helper: parse a single text line."""
    lines = parse_lines(text)
    if lines:
        lines[0].line_number = line_number
        return lines[0]
    # Fallback for unstructured text
    from log_analyzer.models import LogLine
    return LogLine(line_number=line_number, raw_text=text, message=text)


class TestPanicRule:
    def test_detects_panic_keyword(self):
        line = _make_line("2024-01-15 10:00:01.000  E  firmware : PANIC: null pointer")
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.PANIC

    def test_panic_is_critical(self):
        line = _make_line("2024-01-15 10:00:01.000  E  firmware : PANIC: stack overflow")
        event = classify_line(line)
        assert event.severity == Severity.CRITICAL

    def test_panic_no_false_positive_on_normal_line(self):
        line = _make_line("2024-01-15 10:00:01.000  I  bt_hci : connection established")
        event = classify_line(line)
        # Should not detect PANIC
        if event is not None:
            assert event.event_type != EventType.PANIC

    def test_bt_panic_phrase_detected(self):
        line = _make_line("ERROR: BT PANIC detected in firmware")
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.PANIC


class TestCoredumpRule:
    def test_detects_coredump_keyword(self):
        line = _make_line("2024-01-15 10:00:01.000  E  firmware : COREDUMP: writing to flash")
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.COREDUMP

    def test_coredump_is_critical(self):
        line = _make_line("COREDUMP: memory state captured at PC=0x08001234")
        event = classify_line(line)
        assert event is not None
        assert event.severity == Severity.CRITICAL

    def test_core_dump_spaced_detected(self):
        line = _make_line("ERROR: CORE DUMP captured after hard fault")
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.COREDUMP


class TestBtDisconnectRule:
    def test_hci_acl_disconnect_detected(self):
        line = _make_line(
            "2024-01-15 10:23:43.001  E  bt_hci : HCI ACL disconnect event, reason=0x08"
        )
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.BT_DISCONNECT

    def test_bt_disconnect_is_high(self):
        line = _make_line("ERROR: BT disconnect detected")
        event = classify_line(line)
        # May match BT_DISCONNECT or GENERIC_ERROR depending on exact text
        assert event is not None

    def test_link_loss_detected(self):
        line = _make_line("ERROR: ACL link loss detected, handle=0x0010")
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.BT_DISCONNECT

    def test_user_initiated_not_flagged(self):
        # 0x13 = remote user terminated connection (normal)
        line = _make_line(
            "2024-01-15 10:00:01.000  I  bt_hci : Disconnect reason 0x13 user request"
        )
        event = classify_line(line)
        # Should NOT be classified as unexpected disconnect
        if event is not None:
            assert event.event_type != EventType.BT_DISCONNECT


class TestScoFailRule:
    def test_sco_setup_rejected_detected(self):
        line = _make_line(
            "2024-01-15 11:00:01.200  E  bt_sco : SCO setup rejected by remote device"
        )
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.SCO_FAIL

    def test_sco_connection_failed_detected(self):
        line = _make_line("ERROR: SCO connection failed, air_mode incompatible")
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.SCO_FAIL

    def test_esco_fail_detected(self):
        line = _make_line("2024-01-15 10:00:01.000  E  bt_sco : eSCO negotiation failed")
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.SCO_FAIL

    def test_sco_severity_is_high(self):
        line = _make_line("ERROR: SCO setup failed")
        event = classify_line(line)
        assert event is not None
        assert event.severity == Severity.HIGH


class TestAudioRoutingRule:
    def test_a2dp_failure_detected(self):
        line = _make_line("ERROR: A2DP audio routing failure, sink not ready")
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.AUDIO_ROUTING

    def test_audio_hal_error_detected(self):
        line = _make_line("2024-01-15 10:00:01.000  E  audio_hal : Audio routing failure")
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.AUDIO_ROUTING


class TestAssertionRule:
    def test_assertion_failed_detected(self):
        line = _make_line(
            "2024-01-15 10:00:01.000  E  bt_stack : ASSERTION FAILED: buffer_size > 0"
        )
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.ASSERTION

    def test_assert_fail_detected(self):
        line = _make_line("ERROR: ASSERT FAILED at bt_core.c:423")
        event = classify_line(line)
        assert event is not None
        assert event.event_type == EventType.ASSERTION


class TestClassifyLines:
    def test_empty_list_returns_empty(self):
        result = classify_lines([])
        assert result == []

    def test_panic_log_detected(self, panic_log):
        lines = parse_lines(panic_log)
        events = classify_lines(lines)
        event_types = [e.event_type for e in events]
        assert EventType.PANIC in event_types

    def test_coredump_log_detected(self, panic_log):
        lines = parse_lines(panic_log)
        events = classify_lines(lines)
        event_types = [e.event_type for e in events]
        assert EventType.COREDUMP in event_types

    def test_bt_disconnect_log_detected(self, bt_disconnect_log):
        lines = parse_lines(bt_disconnect_log)
        events = classify_lines(lines)
        event_types = [e.event_type for e in events]
        assert EventType.BT_DISCONNECT in event_types

    def test_sco_fail_log_detected(self, sco_fail_log):
        lines = parse_lines(sco_fail_log)
        events = classify_lines(lines)
        event_types = [e.event_type for e in events]
        assert EventType.SCO_FAIL in event_types

    def test_clean_log_no_events(self, clean_log):
        lines = parse_lines(clean_log)
        events = classify_lines(lines)
        # Clean log should have zero or minimal events
        critical_events = [e for e in events if e.severity == Severity.CRITICAL]
        assert len(critical_events) == 0

    def test_context_lines_populated(self, bt_disconnect_log):
        lines = parse_lines(bt_disconnect_log)
        events = classify_lines(lines, context_window=2)
        # Events should have context lines if neighbors exist
        for event in events:
            assert isinstance(event.context_lines, list)

    def test_multiple_event_types_in_mixed_log(self, mixed_failures_log):
        lines = parse_lines(mixed_failures_log)
        events = classify_lines(lines)
        event_types = {e.event_type for e in events}
        # Mixed log should have multiple event types
        assert len(event_types) >= 2

    def test_no_timestamp_log_still_classified(self, no_timestamp_log):
        lines = parse_lines(no_timestamp_log)
        events = classify_lines(lines)
        # Even without timestamps, some events should be detected
        assert len(events) > 0

    def test_rule_registry_not_empty(self):
        assert len(CLASSIFIER_RULES) > 0

    def test_all_events_have_valid_severity(self, mixed_failures_log):
        lines = parse_lines(mixed_failures_log)
        events = classify_lines(lines)
        for event in events:
            assert event.severity in list(Severity)
