"""
Failure event grouper — clusters related events into FailureGroups.
"""
from __future__ import annotations

from .models import AnalysisSource, EventType, FailureEvent, FailureGroup, Severity

_SEVERITY_ORDER = {
    Severity.CRITICAL: 4, Severity.HIGH: 3, Severity.MEDIUM: 2,
    Severity.LOW: 1, Severity.INFO: 0,
}


def _max_severity(events: list[FailureEvent]) -> Severity:
    return max(events, key=lambda e: _SEVERITY_ORDER[e.severity]).severity


def group_events(
    events: list[FailureEvent],
    time_window_seconds: int = 10,
    min_group_size: int = 2,
) -> list[FailureGroup]:
    if not events:
        return []

    groups: list[FailureGroup] = []
    group_counter = 0
    used_event_ids: set[str] = set()

    sorted_events = sorted(events, key=lambda e: e.line_number)

    by_type: dict[EventType, list[FailureEvent]] = {}
    for event in sorted_events:
        by_type.setdefault(event.event_type, []).append(event)

    for event_type, type_events in by_type.items():
        if len(type_events) < min_group_size:
            continue

        clusters = _cluster_events(type_events, time_window_seconds)

        for cluster in clusters:
            if len(cluster) < min_group_size:
                continue

            new_events = [e for e in cluster if e.event_id not in used_event_ids]
            if len(new_events) < min_group_size:
                continue

            group_counter += 1
            group_id = f"GRP-{group_counter:03d}"

            for e in new_events:
                used_event_ids.add(e.event_id)

            start_time = next((e.timestamp for e in new_events if e.timestamp), None)
            end_time = next((e.timestamp for e in reversed(new_events) if e.timestamp), None)

            groups.append(
                FailureGroup(
                    group_id=group_id,
                    group_name=_generate_group_name(event_type, len(new_events)),
                    event_ids=[e.event_id for e in new_events],
                    primary_event_type=event_type,
                    severity=_max_severity(new_events),
                    start_time=start_time,
                    end_time=end_time,
                    event_count=len(new_events),
                    suspected_cause=_infer_suspected_cause(event_type, new_events),
                    analysis_source=AnalysisSource.RULE_BASED,
                )
            )

    return sorted(groups, key=lambda g: _SEVERITY_ORDER[g.severity], reverse=True)


def _cluster_events(events: list[FailureEvent], time_window_seconds: int) -> list[list[FailureEvent]]:
    if not events:
        return []

    clusters: list[list[FailureEvent]] = [[events[0]]]

    for event in events[1:]:
        last_cluster = clusters[-1]
        last_event = last_cluster[-1]

        if event.timestamp and last_event.timestamp:
            delta = abs((event.timestamp - last_event.timestamp).total_seconds())
            if delta <= time_window_seconds:
                last_cluster.append(event)
                continue
        else:
            line_delta = abs(event.line_number - last_event.line_number)
            if line_delta <= 100:
                last_cluster.append(event)
                continue

        clusters.append([event])

    return clusters


def _generate_group_name(event_type: EventType, count: int) -> str:
    type_names = {
        EventType.BT_DISCONNECT: "Bluetooth Disconnection Storm",
        EventType.BT_CONNECT_FAIL: "BT Connection Failure Burst",
        EventType.SCO_FAIL: "SCO Connection Failure Cluster",
        EventType.BLE_FAIL: "BLE Communication Failure Group",
        EventType.AUDIO_ROUTING: "Audio Routing Failure Sequence",
        EventType.PANIC: "Multiple PANIC Events",
        EventType.COREDUMP: "Multiple COREDUMP Events",
        EventType.ASSERTION: "Assertion Failure Cluster",
        EventType.TIMEOUT: "Timeout Storm",
        EventType.TEST_FAILURE: "Cascading Test Failures",
        EventType.GENERIC_ERROR: "Error Burst",
    }
    base_name = type_names.get(event_type, f"{event_type.value} Group")
    return f"{base_name} ({count} events)"


def _infer_suspected_cause(event_type: EventType, events: list[FailureEvent]) -> str:
    count = len(events)
    is_rapid = False
    if all(e.timestamp for e in events) and count >= 3:
        total_span = (events[-1].timestamp - events[0].timestamp).total_seconds()  # type: ignore
        is_rapid = total_span < 10.0

    causes = {
        EventType.BT_DISCONNECT: (
            f"{'Rapid repeated ' if is_rapid else ''}{count} disconnections suggest "
            "RF interference, firmware instability, or profile negotiation failure."
        ),
        EventType.SCO_FAIL: (
            f"{count} SCO failures suggest audio codec negotiation problem or bandwidth contention."
        ),
        EventType.BLE_FAIL: (
            f"{count} BLE failures may indicate connection parameter negotiation issue."
        ),
        EventType.AUDIO_ROUTING: (
            f"{count} audio routing failures suggest A2DP sink not ready or AudioFlinger crash."
        ),
        EventType.BT_CONNECT_FAIL: (
            f"{count} connection failures suggest device out of range or page timeout threshold too low."
        ),
        EventType.TIMEOUT: (
            f"{'Storm of ' if is_rapid else ''}{count} timeouts suggest resource starvation or deadlock."
        ),
        EventType.TEST_FAILURE: (
            f"{count} test failures may indicate setup/teardown issue or shared state contamination."
        ),
    }

    return causes.get(
        event_type,
        f"{count} related {event_type.value} events clustered — review context lines for trigger."
    )
