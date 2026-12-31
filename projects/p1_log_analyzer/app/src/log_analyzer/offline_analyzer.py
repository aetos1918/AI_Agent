"""
Offline (rule-based) log analyzer — no LLM required.
Deterministic: same input always produces same output.
"""
from __future__ import annotations

import hashlib
import logging
from datetime import datetime
from pathlib import Path

from .classifier import classify_lines
from .grouper import group_events
from .models import EventType, FailureEvent, IncidentSummary, Severity
from .parser import parse_lines

logger = logging.getLogger(__name__)


def _build_rule_based_summary(events: list[FailureEvent], source_file: str) -> str:
    if not events:
        return f"No failure events detected in '{source_file}'. Log appears clean."

    critical_events = [e for e in events if e.severity == Severity.CRITICAL]
    high_events = [e for e in events if e.severity == Severity.HIGH]
    type_counts: dict[EventType, int] = {}
    for e in events:
        type_counts[e.event_type] = type_counts.get(e.event_type, 0) + 1

    parts: list[str] = []
    if critical_events:
        panic_count = type_counts.get(EventType.PANIC, 0)
        dump_count = type_counts.get(EventType.COREDUMP, 0)
        if panic_count:
            parts.append(f"{panic_count} PANIC event(s)")
        if dump_count:
            parts.append(f"{dump_count} COREDUMP event(s)")

    if high_events:
        for etype, label in [
            (EventType.BT_DISCONNECT, "BT disconnection(s)"),
            (EventType.SCO_FAIL, "SCO failure(s)"),
            (EventType.AUDIO_ROUTING, "audio routing failure(s)"),
            (EventType.BT_CONNECT_FAIL, "BT connection failure(s)"),
        ]:
            count = type_counts.get(etype, 0)
            if count:
                parts.append(f"{count} {label}")

    top = " and ".join(parts) if parts else f"{len(events)} failure event(s)"
    summary = (
        f"Rule-based analysis of '{source_file}' found {len(events)} failure event(s): {top}. "
    )

    if critical_events:
        summary += (
            "CRITICAL events present — immediate investigation required. "
            "Do not dismiss PANIC/COREDUMP events without firmware team review."
        )
    elif high_events:
        summary += (
            "HIGH severity events detected — service impact likely. "
            "Review disconnect reasons and connection patterns."
        )
    else:
        summary += "No CRITICAL or HIGH severity events detected in this analysis."

    return summary


def _build_top_patterns(events: list[FailureEvent]) -> list[str]:
    type_counts: dict[EventType, int] = {}
    for e in events:
        type_counts[e.event_type] = type_counts.get(e.event_type, 0) + 1
    patterns = []
    for event_type, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
        patterns.append(f"{event_type.value}: {count} occurrence(s)")
    return patterns


def _build_immediate_actions(events: list[FailureEvent]) -> list[str]:
    actions: list[str] = []
    has_panic = any(e.event_type == EventType.PANIC for e in events)
    has_coredump = any(e.event_type == EventType.COREDUMP for e in events)
    has_bt_disc = any(e.event_type == EventType.BT_DISCONNECT for e in events)
    has_sco = any(e.event_type == EventType.SCO_FAIL for e in events)
    has_audio = any(e.event_type == EventType.AUDIO_ROUTING for e in events)
    has_timeout = any(e.event_type == EventType.TIMEOUT for e in events)
    has_test_fail = any(e.event_type == EventType.TEST_FAILURE for e in events)
    has_ble = any(e.event_type == EventType.BLE_FAIL for e in events)

    if has_panic:
        actions.append(
            "PANIC detected: Collect full coredump file and stack trace. "
            "File bug with firmware team immediately. Do not reboot before collecting dump."
        )
    if has_coredump:
        actions.append(
            "COREDUMP detected: Run coredump analyzer (crash_tool or GDB) on the dump file. "
            "Compare PC/LR registers against firmware symbol table."
        )
    if has_bt_disc:
        disc_events = [e for e in events if e.event_type == EventType.BT_DISCONNECT]
        actions.append(
            f"{len(disc_events)} BT disconnect(s) found: Extract HCI disconnect reason codes. "
            "Codes: 0x08=connection timeout, 0x13=remote user, 0x22=LMP response timeout."
        )
    if has_sco:
        actions.append(
            "SCO failure: Verify codec negotiation sequence in HCI logs. "
            "Check if remote device supports eSCO and verify air coding format compatibility."
        )
    if has_audio:
        actions.append(
            "Audio routing failure: Check AudioFlinger dump. "
            "Verify A2DP sink state machine is not stuck in suspended state."
        )
    if has_ble:
        actions.append(
            "BLE failure: Check GATT server configuration and MTU negotiation. "
            "Verify connection interval parameters are within spec."
        )
    if has_timeout:
        actions.append(
            "Timeouts detected: Check system load during timeout window. "
            "Review HCI command timeout threshold configuration."
        )
    if has_test_fail:
        actions.append(
            "Test failures detected: Review test setup/teardown logs. "
            "Check for state leakage between test cases."
        )
    if not actions:
        actions.append(
            "No CRITICAL/HIGH events found. "
            "Review WARNING-level events if behavior is unexpected."
        )
    return actions


def _generate_report_id(source: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    h = hashlib.md5(f"{source}{ts}".encode()).hexdigest()[:6].upper()
    return f"RPT-{ts}-{h}"


def analyze_text(
    text: str,
    source_name: str = "inline_text",
    time_window_seconds: int = 10,
) -> IncidentSummary:
    logger.info("Starting offline analysis of '%s'", source_name)
    lines = parse_lines(text)
    events = classify_lines(lines)
    groups = group_events(events, time_window_seconds=time_window_seconds)
    affected_components = sorted(set(e.component for e in events))

    severity_counts = {s: 0 for s in Severity}
    for e in events:
        severity_counts[e.severity] += 1

    return IncidentSummary(
        report_id=_generate_report_id(source_name),
        source_file=source_name,
        analysis_mode="offline",
        total_lines_parsed=len(lines),
        total_events_found=len(events),
        critical_count=severity_counts[Severity.CRITICAL],
        high_count=severity_counts[Severity.HIGH],
        medium_count=severity_counts[Severity.MEDIUM],
        low_count=severity_counts[Severity.LOW],
        events=events,
        groups=groups,
        affected_components=affected_components,
        rule_based_summary=_build_rule_based_summary(events, source_name),
        top_failure_patterns=_build_top_patterns(events),
        immediate_actions=_build_immediate_actions(events),
        llm_analysis=None,
    )


def analyze_file(path: "str | Path", time_window_seconds: int = 10) -> IncidentSummary:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Log file not found: {path}")
    text = p.read_text(encoding="utf-8", errors="replace")
    return analyze_text(text, source_name=p.name, time_window_seconds=time_window_seconds)
