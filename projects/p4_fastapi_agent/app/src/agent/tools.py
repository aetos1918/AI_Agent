"""
Agent tools — the functions the agent can call.

Design: Each tool is a pure function (data-in, data-out).
Tools have no side effects on agent state.
The workflow executes tools and stores ToolResult in AgentState.

All tools work offline using synthetic data files.
"""

from __future__ import annotations

import json
import logging
import re
import time
from pathlib import Path
from typing import Any

from agent.models import ToolCall, ToolName, ToolResult

logger = logging.getLogger(__name__)

# Data directory
_DATA_DIR = Path(__file__).parent.parent.parent / "data"


# ---------------------------------------------------------------------------
# Synthetic data loaders
# ---------------------------------------------------------------------------


def _load_json(filename: str) -> Any:
    path = _DATA_DIR / filename
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _load_text(filename: str) -> str:
    path = _DATA_DIR / filename
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Tool: read_test_report
# ---------------------------------------------------------------------------


def read_test_report(parameters: dict[str, Any]) -> dict[str, Any]:
    """Read a synthetic test report from local data files.

    Parameters:
        report_id: Optional report ID (defaults to latest)
        report_type: "bt_disconnect" | "audio_quality" | "connection"

    Returns:
        Report dict with test_name, timestamp, failures, pass_rate, details
    """
    report_type = parameters.get("report_type", "bt_disconnect")
    report_id = parameters.get("report_id", "latest")

    report_map = {
        "bt_disconnect": "test_report_bt_disconnect.json",
        "audio_quality": "test_report_audio.json",
        "connection": "test_report_connection.json",
        "latest": "test_report_bt_disconnect.json",
    }
    filename = report_map.get(report_type, "test_report_bt_disconnect.json")
    data = _load_json(filename)

    if not data:
        # Return synthetic fallback
        return {
            "report_id": report_id,
            "test_name": "BT Disconnect Storm Test",
            "timestamp": "2026-12-06T01:00:00Z",
            "total_tests": 100,
            "passed": 72,
            "failed": 28,
            "pass_rate": 72.0,
            "top_failures": [
                {"name": "test_reconnect_after_disconnect", "count": 12, "severity": "HIGH"},
                {"name": "test_stable_connection_30min", "count": 9, "severity": "MEDIUM"},
                {"name": "test_audio_during_reconnect", "count": 7, "severity": "HIGH"},
            ],
            "summary": "28 failures detected, primarily around BT reconnection after disconnect events.",
        }
    return data


# ---------------------------------------------------------------------------
# Tool: analyze_failures
# ---------------------------------------------------------------------------


def analyze_failures(parameters: dict[str, Any]) -> dict[str, Any]:
    """Analyze a failure list and return root-cause hypotheses.

    Parameters:
        failures: list of failure dicts (from read_test_report)
        context: optional additional context string

    Returns:
        analysis dict with root_causes, recommendations, priority
    """
    failures = parameters.get("failures", [])
    context = parameters.get("context", "")

    if not failures:
        # Analyze from most recent report
        report = read_test_report({"report_type": "bt_disconnect"})
        failures = report.get("top_failures", [])

    high_severity = [f for f in failures if f.get("severity") == "HIGH"]
    total_count = sum(f.get("count", 1) for f in failures)

    # Deterministic pattern analysis (offline)
    root_causes = []
    recommendations = []

    failure_names = " ".join(f.get("name", "") for f in failures).lower()

    if "reconnect" in failure_names or "disconnect" in failure_names:
        root_causes.append({
            "cause": "BT stack reconnection timeout",
            "confidence": 0.85,
            "evidence": "Multiple failures involve reconnect/disconnect sequences",
        })
        recommendations.append("Increase BT reconnection timeout from 2s to 5s")
        recommendations.append("Add retry logic with exponential backoff")

    if "audio" in failure_names:
        root_causes.append({
            "cause": "Audio routing race condition during BT state change",
            "confidence": 0.72,
            "evidence": "Audio failures correlate with BT disconnect events",
        })
        recommendations.append("Implement audio focus management during BT transitions")

    if "stable" in failure_names or "30min" in failure_names:
        root_causes.append({
            "cause": "Memory leak in BT profile manager (long-running sessions)",
            "confidence": 0.65,
            "evidence": "Failures increase with session duration",
        })
        recommendations.append("Profile memory usage over 30+ minute sessions")

    if not root_causes:
        root_causes.append({
            "cause": "Unknown — insufficient data for pattern matching",
            "confidence": 0.3,
            "evidence": f"Analyzed {len(failures)} failure types",
        })
        recommendations.append("Collect more detailed logs with stack traces")

    return {
        "total_failures_analyzed": total_count,
        "high_severity_count": len(high_severity),
        "root_causes": root_causes,
        "recommendations": recommendations,
        "priority": "CRITICAL" if len(high_severity) > 2 else "HIGH",
        "context_used": bool(context),
    }


# ---------------------------------------------------------------------------
# Tool: search_documentation
# ---------------------------------------------------------------------------


def search_documentation(parameters: dict[str, Any]) -> dict[str, Any]:
    """Search local technical documentation for relevant information.

    Parameters:
        query: Search query string
        doc_type: "bt_spec" | "audio_api" | "test_framework" | "all"

    Returns:
        list of matching document excerpts
    """
    query = parameters.get("query", "").lower()
    doc_type = parameters.get("doc_type", "all")

    # Synthetic documentation snippets
    all_docs = [
        {
            "doc_id": "BT_SPEC_001",
            "title": "Bluetooth Reconnection Specification",
            "type": "bt_spec",
            "content": "BT reconnection must complete within 5 seconds per spec BT-CORE-4.2. "
                       "If reconnection fails, device shall enter pairing mode after 3 retries. "
                       "Audio profile (A2DP/HFP) must re-establish within 1s of ACL link restore.",
            "keywords": ["reconnect", "disconnect", "bt", "bluetooth", "pairing", "timeout"],
        },
        {
            "doc_id": "AUDIO_API_002",
            "title": "Audio Routing API Reference",
            "type": "audio_api",
            "content": "AudioManager.setRouting() must be called with ACTION_AUDIO_BECOMING_NOISY "
                       "intent to handle BT disconnection gracefully. Race conditions may occur "
                       "if audio focus is not released before BT profile disconnect.",
            "keywords": ["audio", "routing", "focus", "bt", "race condition", "noisy"],
        },
        {
            "doc_id": "TEST_FW_003",
            "title": "SSDK Test Framework Guide",
            "type": "test_framework",
            "content": "SSDK robustness tests use ADB to simulate BT disconnect/reconnect cycles. "
                       "Test duration should not exceed 10 minutes without checkpointing state. "
                       "Use bt_state.py helper to query current BT connection status.",
            "keywords": ["ssdk", "adb", "test", "robustness", "checkpoint", "bt_state"],
        },
        {
            "doc_id": "BT_SPEC_004",
            "title": "BT Stack Memory Management",
            "type": "bt_spec",
            "content": "BT stack allocates 256KB for each active profile. Memory is NOT "
                       "automatically freed when profile disconnects — must call btif_cleanup() "
                       "explicitly. Known issue in firmware <2.4.1: memory leak in A2DP sink.",
            "keywords": ["memory", "leak", "profile", "cleanup", "firmware", "a2dp"],
        },
        {
            "doc_id": "TEST_FW_005",
            "title": "Known Flaky Tests Registry",
            "type": "test_framework",
            "content": "test_stable_connection_30min: flaky due to test environment RF interference. "
                       "test_audio_during_reconnect: environment-dependent, disable in CI. "
                       "These are infrastructure issues, not product bugs.",
            "keywords": ["flaky", "known", "rf", "interference", "ci", "disable"],
        },
    ]

    # Filter by doc_type
    if doc_type != "all":
        docs = [d for d in all_docs if d["type"] == doc_type]
    else:
        docs = all_docs

    # Score by keyword overlap
    query_words = set(re.findall(r"[a-z]+", query))
    scored = []
    for doc in docs:
        kw_set = set(doc["keywords"])
        overlap = len(query_words & kw_set)
        # Also check content
        content_matches = sum(1 for w in query_words if w in doc["content"].lower())
        score = overlap * 2 + content_matches
        if score > 0:
            scored.append((score, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = [d for _, d in scored[:3]]

    return {
        "query": query,
        "doc_type_filter": doc_type,
        "results_count": len(results),
        "results": [
            {
                "doc_id": r["doc_id"],
                "title": r["title"],
                "excerpt": r["content"][:300],
            }
            for r in results
        ],
    }


# ---------------------------------------------------------------------------
# Tool: query_test_results
# ---------------------------------------------------------------------------


def query_test_results(parameters: dict[str, Any]) -> dict[str, Any]:
    """Query a local test results dataset.

    Parameters:
        test_name: Optional filter by test name
        status: "FAILED" | "PASSED" | "ALL"
        limit: Max results (default 10)
        date_from: Optional ISO date filter

    Returns:
        list of test result records
    """
    data = _load_json("test_results_dataset.json")
    test_name = parameters.get("test_name", "").lower()
    status_filter = parameters.get("status", "ALL").upper()
    limit = int(parameters.get("limit", 10))

    # Use synthetic data if file not found
    if not data:
        data = {
            "results": [
                {"test_id": f"T{i:03d}", "name": "test_bt_reconnect", "status": "FAILED",
                 "duration_s": 12.3, "error": "Timeout after 2000ms",
                 "timestamp": "2026-12-06T00:00:00Z"}
                for i in range(1, 15)
            ] + [
                {"test_id": f"T{i:03d}", "name": "test_audio_quality", "status": "PASSED",
                 "duration_s": 5.1, "error": "",
                 "timestamp": "2026-12-06T00:00:00Z"}
                for i in range(15, 25)
            ]
        }

    results = data.get("results", [])

    # Apply filters
    if test_name:
        results = [r for r in results if test_name in r.get("name", "").lower()]
    if status_filter != "ALL":
        results = [r for r in results if r.get("status", "") == status_filter]

    results = results[:limit]

    return {
        "total_matching": len(results),
        "status_filter": status_filter,
        "test_name_filter": test_name or "(none)",
        "results": results,
        "summary": {
            "failed": sum(1 for r in results if r.get("status") == "FAILED"),
            "passed": sum(1 for r in results if r.get("status") == "PASSED"),
        },
    }


# ---------------------------------------------------------------------------
# Tool: get_known_issues
# ---------------------------------------------------------------------------


def get_known_issues(parameters: dict[str, Any]) -> dict[str, Any]:
    """Return known issues database for a product/component.

    Parameters:
        component: "bluetooth" | "audio" | "connection" | "all"
        severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "ALL"

    Returns:
        list of known issue records
    """
    component = parameters.get("component", "all").lower()
    severity_filter = parameters.get("severity", "ALL").upper()

    known_issues = [
        {
            "issue_id": "BT-1234",
            "component": "bluetooth",
            "severity": "HIGH",
            "title": "BT reconnection timeout too short in noisy RF environment",
            "status": "OPEN",
            "workaround": "Set BT_RECONNECT_TIMEOUT=5000 in device config",
            "affected_versions": ["2.3.0", "2.3.1"],
        },
        {
            "issue_id": "AUDIO-567",
            "component": "audio",
            "severity": "HIGH",
            "title": "Audio routing race condition during rapid BT connect/disconnect",
            "status": "IN_PROGRESS",
            "workaround": "Avoid rapid connect/disconnect cycles (< 2s apart)",
            "affected_versions": ["2.3.x"],
        },
        {
            "issue_id": "BT-1235",
            "component": "bluetooth",
            "severity": "MEDIUM",
            "title": "Memory leak in BT A2DP sink after 1000+ connections",
            "status": "FIXED",
            "workaround": "Fixed in firmware 2.4.1",
            "affected_versions": ["< 2.4.1"],
        },
        {
            "issue_id": "CONN-089",
            "component": "connection",
            "severity": "CRITICAL",
            "title": "BT stack crash on simultaneous A2DP + HFP profile reconnect",
            "status": "OPEN",
            "workaround": "Do not reconnect A2DP and HFP simultaneously",
            "affected_versions": ["2.3.1"],
        },
    ]

    if component != "all":
        known_issues = [i for i in known_issues if i["component"] == component]
    if severity_filter != "ALL":
        known_issues = [i for i in known_issues if i["severity"] == severity_filter]

    return {
        "component_filter": component,
        "severity_filter": severity_filter,
        "total_issues": len(known_issues),
        "open_issues": sum(1 for i in known_issues if i["status"] == "OPEN"),
        "issues": known_issues,
    }


# ---------------------------------------------------------------------------
# Tool: generate_report
# ---------------------------------------------------------------------------


def generate_report(parameters: dict[str, Any]) -> dict[str, Any]:
    """Generate a structured investigation report from accumulated context.

    Parameters:
        title: Report title
        findings: list of finding strings
        recommendations: list of recommendation strings
        priority: "CRITICAL" | "HIGH" | "MEDIUM"

    Returns:
        Formatted report dict
    """
    title = parameters.get("title", "Engineering Investigation Report")
    findings = parameters.get("findings", [])
    recommendations = parameters.get("recommendations", [])
    priority = parameters.get("priority", "HIGH")

    report_lines = [
        f"# {title}",
        f"Generated: 2026-12-06T{time.strftime('%H:%M:%S')}Z",
        f"Priority: {priority}",
        "",
        "## Findings",
    ]
    for i, f in enumerate(findings, 1):
        report_lines.append(f"{i}. {f}")

    report_lines += ["", "## Recommendations"]
    for i, r in enumerate(recommendations, 1):
        report_lines.append(f"{i}. {r}")

    report_lines += ["", "## Next Steps"]
    report_lines.append("1. Assign high-priority issues to firmware team")
    report_lines.append("2. Run regression suite after each fix")
    report_lines.append("3. Update known issues database with findings")

    return {
        "title": title,
        "priority": priority,
        "findings_count": len(findings),
        "recommendations_count": len(recommendations),
        "report_text": "\n".join(report_lines),
        "status": "GENERATED",
    }


# ---------------------------------------------------------------------------
# Tool registry and dispatcher
# ---------------------------------------------------------------------------


TOOL_REGISTRY: dict[ToolName, callable] = {
    ToolName.READ_TEST_REPORT: read_test_report,
    ToolName.ANALYZE_FAILURES: analyze_failures,
    ToolName.SEARCH_DOCUMENTATION: search_documentation,
    ToolName.QUERY_TEST_RESULTS: query_test_results,
    ToolName.GET_KNOWN_ISSUES: get_known_issues,
    ToolName.GENERATE_REPORT: generate_report,
}


def execute_tool(tool_call: ToolCall) -> ToolResult:
    """Execute a tool call and return a ToolResult.

    Handles all exceptions gracefully — tool failures never crash the agent.
    """
    t0 = time.monotonic()
    tool_fn = TOOL_REGISTRY.get(tool_call.tool_name)

    if tool_fn is None:
        return ToolResult(
            tool_name=tool_call.tool_name,
            success=False,
            error=f"Unknown tool: {tool_call.tool_name}",
            execution_time_ms=0.0,
        )

    try:
        logger.info("Executing tool: %s", tool_call.tool_name)
        output = tool_fn(tool_call.parameters)
        elapsed_ms = (time.monotonic() - t0) * 1000
        logger.info("Tool %s completed in %.0fms", tool_call.tool_name, elapsed_ms)
        return ToolResult(
            tool_name=tool_call.tool_name,
            success=True,
            output=output,
            execution_time_ms=elapsed_ms,
        )
    except Exception as exc:
        elapsed_ms = (time.monotonic() - t0) * 1000
        logger.error("Tool %s failed: %s", tool_call.tool_name, exc)
        return ToolResult(
            tool_name=tool_call.tool_name,
            success=False,
            error=str(exc),
            execution_time_ms=elapsed_ms,
        )
