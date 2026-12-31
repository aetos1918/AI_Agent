"""
Rule-based failure classifier for Bluetooth and audio engineering logs.
Each rule is a pure function: (LogLine) -> FailureEvent | None

HOW TO ADD A NEW RULE (Independent Challenge):
1. Define: def classify_<name>(line: LogLine) -> FailureEvent | None
2. Add it to CLASSIFIER_RULES list
3. Write a test in tests/test_classifier.py
4. Done — no other files need to change
"""
from __future__ import annotations

import re
from typing import Callable

from .models import AnalysisSource, EventType, FailureEvent, LogLine, Severity

ClassifierRule = Callable[[LogLine], FailureEvent | None]

_event_counter = 0


def _make_event_id() -> str:
    global _event_counter
    _event_counter += 1
    return f"EVT-{_event_counter:04d}"


def _reset_counter() -> None:
    global _event_counter
    _event_counter = 0


def _text(line: LogLine) -> str:
    return (line.raw_text + " " + line.message).upper()


def _classify_panic(line: LogLine) -> FailureEvent | None:
    t = _text(line)
    if not re.search(r"\bPANIC\b", t):
        return None
    reason_match = re.search(r"PANIC[:\s]+(.{0,80})", line.raw_text, re.IGNORECASE)
    description = reason_match.group(1).strip() if reason_match else "Firmware PANIC detected"
    return FailureEvent(
        event_id=_make_event_id(), event_type=EventType.PANIC, severity=Severity.CRITICAL,
        component=line.component or "firmware", timestamp=line.timestamp,
        line_number=line.line_number, raw_line=line.raw_text,
        description=f"PANIC: {description}", observed_evidence=[line.raw_text],
        analysis_source=AnalysisSource.OBSERVED,
    )


def _classify_coredump(line: LogLine) -> FailureEvent | None:
    t = _text(line)
    if not any(kw in t for kw in ("COREDUMP", "CORE DUMP", "CORE_DUMP", "CRASH DUMP")):
        return None
    return FailureEvent(
        event_id=_make_event_id(), event_type=EventType.COREDUMP, severity=Severity.CRITICAL,
        component=line.component or "firmware", timestamp=line.timestamp,
        line_number=line.line_number, raw_line=line.raw_text,
        description="COREDUMP detected — firmware memory state captured after hard fault",
        observed_evidence=[line.raw_text], analysis_source=AnalysisSource.OBSERVED,
    )


def _classify_bt_disconnect(line: LogLine) -> FailureEvent | None:
    t = _text(line)
    patterns = [
        r"HCI.*DISCONNECT", r"LINK.*LOSS", r"ACL.*DISCONNECT",
        r"BT.*DISCONNECT(?:ED)?(?!\s+REQUESTED)", r"CONNECTION.*DROPPED",
        r"REMOTE.*DEVICE.*DISCONNECTED",
    ]
    if not any(re.search(p, t) for p in patterns):
        return None
    clean_patterns = ["USER.*REQUEST", "NORMAL.*DISCONNECT", "REASON.*0X13", "REASON.*0X16"]
    if any(re.search(p, t) for p in clean_patterns):
        return None
    reason_match = re.search(r"(?:REASON|CODE)[=:\s]+0x([0-9A-Fa-f]+)", line.raw_text, re.IGNORECASE)
    reason_str = f" (reason=0x{reason_match.group(1)})" if reason_match else ""
    return FailureEvent(
        event_id=_make_event_id(), event_type=EventType.BT_DISCONNECT, severity=Severity.HIGH,
        component=line.component or "bt_hci", timestamp=line.timestamp,
        line_number=line.line_number, raw_line=line.raw_text,
        description=f"Unexpected Bluetooth disconnection{reason_str}",
        observed_evidence=[line.raw_text], analysis_source=AnalysisSource.OBSERVED,
    )


def _classify_sco_fail(line: LogLine) -> FailureEvent | None:
    t = _text(line)
    patterns = [
        r"SCO.*(?:FAIL|ERROR|REJECT|TIMEOUT|DISCONNECT)", r"(?:FAIL|ERROR).*SCO",
        r"SCO.*SETUP.*(?:FAIL|REJECT)", r"eSCO.*(?:FAIL|ERROR)",
        r"SYNCHRONOUS.*CONNECTION.*(?:FAIL|REJECT)", r"SCO.*CONN.*(?:NOT.*ACCEPT|REFUSED)",
    ]
    if not any(re.search(p, t) for p in patterns):
        return None
    return FailureEvent(
        event_id=_make_event_id(), event_type=EventType.SCO_FAIL, severity=Severity.HIGH,
        component=line.component or "bt_sco", timestamp=line.timestamp,
        line_number=line.line_number, raw_line=line.raw_text,
        description="SCO connection failure — voice/audio call link affected",
        observed_evidence=[line.raw_text], analysis_source=AnalysisSource.OBSERVED,
    )


def _classify_ble_fail(line: LogLine) -> FailureEvent | None:
    t = _text(line)
    patterns = [
        r"BLE.*(?:FAIL|ERROR|TIMEOUT|DISCONNECT)", r"GATT.*(?:FAIL|ERROR|TIMEOUT)",
        r"ATT.*(?:ERROR|TIMEOUT)", r"BLE.*CONNECT.*(?:FAIL|TIMEOUT)",
        r"LE.*LINK.*(?:FAIL|LOST|DROP)", r"ADVERTISEMENT.*(?:FAIL|TIMEOUT)",
    ]
    if not any(re.search(p, t) for p in patterns):
        return None
    return FailureEvent(
        event_id=_make_event_id(), event_type=EventType.BLE_FAIL, severity=Severity.MEDIUM,
        component=line.component or "bt_ble", timestamp=line.timestamp,
        line_number=line.line_number, raw_line=line.raw_text,
        description="BLE connection/communication failure",
        observed_evidence=[line.raw_text], analysis_source=AnalysisSource.OBSERVED,
    )


def _classify_audio_routing(line: LogLine) -> FailureEvent | None:
    t = _text(line)
    patterns = [
        r"AUDIO.*ROUTING.*(?:FAIL|ERROR)", r"AUDIO.*(?:FAIL|ERROR|DROP)",
        r"A2DP.*(?:FAIL|ERROR|DROP|SUSPEND)", r"AUDIO.*HAL.*(?:ERROR|CRASH|FAIL)",
        r"PCM.*(?:FAIL|ERROR|OVERFLOW|UNDERRUN)", r"CODEC.*(?:ERROR|FAIL|NOT.*SUPPORT)",
        r"AUDIO.*FOCUS.*(?:LOSS|FAIL)",
    ]
    if not any(re.search(p, t) for p in patterns):
        return None
    return FailureEvent(
        event_id=_make_event_id(), event_type=EventType.AUDIO_ROUTING, severity=Severity.HIGH,
        component=line.component or "audio_hal", timestamp=line.timestamp,
        line_number=line.line_number, raw_line=line.raw_text,
        description="Audio routing or HAL failure detected",
        observed_evidence=[line.raw_text], analysis_source=AnalysisSource.OBSERVED,
    )


def _classify_bt_connect_fail(line: LogLine) -> FailureEvent | None:
    t = _text(line)
    patterns = [
        r"(?:BT|BLUETOOTH).*CONNECT.*(?:FAIL|ERROR|TIMEOUT|REFUSED)",
        r"PAGE.*TIMEOUT", r"CONNECTION.*(?:ATTEMPT.*FAIL|REFUSED|REJECTED)",
        r"HCI.*CREATE.*CONNECT.*(?:FAIL|TIMEOUT)", r"PROFILE.*CONNECT.*FAIL",
        r"L2CAP.*CONNECT.*(?:FAIL|REJECT)", r"RFCOMM.*CONNECT.*(?:FAIL|REJECT)",
    ]
    if not any(re.search(p, t) for p in patterns):
        return None
    return FailureEvent(
        event_id=_make_event_id(), event_type=EventType.BT_CONNECT_FAIL, severity=Severity.HIGH,
        component=line.component or "bt_stack", timestamp=line.timestamp,
        line_number=line.line_number, raw_line=line.raw_text,
        description="Bluetooth connection establishment failed",
        observed_evidence=[line.raw_text], analysis_source=AnalysisSource.OBSERVED,
    )


def _classify_assertion(line: LogLine) -> FailureEvent | None:
    t = _text(line)
    patterns = [
        r"\bASSERT(?:ION)?\s*(?:FAIL|ERROR|FAILED)", r"ASSERT\s*\(",
        r"ASSERTIONERROR", r"ASSERTION.*VIOLATED",
    ]
    if not any(re.search(p, t) for p in patterns):
        return None
    return FailureEvent(
        event_id=_make_event_id(), event_type=EventType.ASSERTION, severity=Severity.HIGH,
        component=line.component or "unknown", timestamp=line.timestamp,
        line_number=line.line_number, raw_line=line.raw_text,
        description="Assertion failure — programmer contract violated",
        observed_evidence=[line.raw_text], analysis_source=AnalysisSource.OBSERVED,
    )


def _classify_timeout(line: LogLine) -> FailureEvent | None:
    t = _text(line)
    patterns = [
        r"(?:CONNECT|COMMAND|RESPONSE|ACK|SYNC|OPERATION).*TIMEOUT",
        r"TIMEOUT.*(?:CONNECT|COMMAND|RESPONSE|WAIT)",
        r"TIMED?\s*OUT", r"WATCHDOG.*EXPIRE", r"HCI.*TIMEOUT",
    ]
    if not any(re.search(p, t) for p in patterns):
        return None
    return FailureEvent(
        event_id=_make_event_id(), event_type=EventType.TIMEOUT, severity=Severity.MEDIUM,
        component=line.component or "unknown", timestamp=line.timestamp,
        line_number=line.line_number, raw_line=line.raw_text,
        description="Timeout detected — possible resource contention or hardware delay",
        observed_evidence=[line.raw_text], analysis_source=AnalysisSource.OBSERVED,
    )


def _classify_test_failure(line: LogLine) -> FailureEvent | None:
    t = _text(line)
    patterns = [
        r"FAILED\s+TEST", r"TEST.*FAILED", r"TESTCASE.*FAIL",
        r"TEST.*ASSERT.*FAIL", r"\bFAILED\b.*::", r"E\s+ASSERT(?:ION)?ERROR",
    ]
    if not any(re.search(p, t) for p in patterns):
        return None
    return FailureEvent(
        event_id=_make_event_id(), event_type=EventType.TEST_FAILURE, severity=Severity.HIGH,
        component=line.component or "test_framework", timestamp=line.timestamp,
        line_number=line.line_number, raw_line=line.raw_text,
        description="Automation test case failure",
        observed_evidence=[line.raw_text], analysis_source=AnalysisSource.OBSERVED,
    )


def _classify_generic_error(line: LogLine) -> FailureEvent | None:
    if line.level not in ("ERROR", "CRITICAL", "FATAL"):
        t = _text(line)
        if not re.search(r"\bERROR\b|\bCRITICAL\b|\bFATAL\b", t):
            return None
    return FailureEvent(
        event_id=_make_event_id(), event_type=EventType.GENERIC_ERROR, severity=Severity.MEDIUM,
        component=line.component or "unknown", timestamp=line.timestamp,
        line_number=line.line_number, raw_line=line.raw_text,
        description=f"Generic error: {line.message[:120]}",
        observed_evidence=[line.raw_text], analysis_source=AnalysisSource.OBSERVED,
    )


CLASSIFIER_RULES: list[ClassifierRule] = [
    _classify_panic, _classify_coredump, _classify_bt_disconnect,
    _classify_sco_fail, _classify_ble_fail, _classify_audio_routing,
    _classify_bt_connect_fail, _classify_assertion, _classify_timeout,
    _classify_test_failure, _classify_generic_error,
]


def classify_line(line: LogLine) -> FailureEvent | None:
    for rule in CLASSIFIER_RULES:
        event = rule(line)
        if event is not None:
            return event
    return None


def classify_lines(lines: list[LogLine], context_window: int = 5) -> list[FailureEvent]:
    _reset_counter()
    events: list[FailureEvent] = []
    n = len(lines)
    for i, line in enumerate(lines):
        event = classify_line(line)
        if event is not None:
            start = max(0, i - context_window)
            end = min(n, i + context_window + 1)
            context = [lines[j].raw_text for j in range(start, end) if j != i]
            event.context_lines = context
            events.append(event)
    return events
