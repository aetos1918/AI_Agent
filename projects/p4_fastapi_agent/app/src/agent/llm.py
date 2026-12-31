"""
LLM provider for the agent — MOCK (offline) + real providers.

MOCK provider:
  - Deterministic rule-based tool selection
  - No API key, no network
  - Based on keyword matching in task description
  - Suitable for offline testing and CI

Real providers: Gemini, Groq, OpenAI (all optional)
  - Each generates a plan + selects tools + synthesises final answer
  - Temperature=0 for deterministic outputs

Design: LLMProvider protocol — all providers share the same interface:
    plan(state) → str           (investigation plan)
    select_tools(state) → list[ToolCall]  (tool selection)
    synthesize(state) → str     (final answer from results)
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

from agent.models import AgentState, ToolCall, ToolName

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# MOCK LLM — deterministic keyword-based tool selection
# ---------------------------------------------------------------------------


_TASK_TOOL_MAP: list[tuple[list[str], ToolName, dict[str, Any]]] = [
    # keywords → tool, default_params
    (["report", "read", "latest", "test", "results"],
     ToolName.READ_TEST_REPORT, {"report_type": "bt_disconnect"}),
    (["failure", "analyze", "cause", "root", "why", "failed"],
     ToolName.ANALYZE_FAILURES, {}),
    (["search", "documentation", "spec", "docs", "reference", "api"],
     ToolName.SEARCH_DOCUMENTATION, {"query": "", "doc_type": "all"}),
    (["query", "dataset", "data", "records", "history"],
     ToolName.QUERY_TEST_RESULTS, {"status": "FAILED", "limit": 10}),
    (["known", "issues", "bugs", "defects", "jira"],
     ToolName.GET_KNOWN_ISSUES, {"component": "all"}),
    (["report", "generate", "summary", "investigation", "write"],
     ToolName.GENERATE_REPORT, {"title": "Investigation Report", "findings": [], "recommendations": []}),
]

_INVESTIGATION_SEQUENCE = [
    ToolCall(
        tool_name=ToolName.READ_TEST_REPORT,
        parameters={"report_type": "bt_disconnect"},
        reasoning="First step: read the latest test report to understand what failed",
    ),
    ToolCall(
        tool_name=ToolName.ANALYZE_FAILURES,
        parameters={},
        reasoning="Analyze the failures to identify root causes",
    ),
    ToolCall(
        tool_name=ToolName.SEARCH_DOCUMENTATION,
        parameters={"query": "BT reconnection timeout memory leak", "doc_type": "all"},
        reasoning="Search documentation for known issues matching the failure patterns",
    ),
    ToolCall(
        tool_name=ToolName.GET_KNOWN_ISSUES,
        parameters={"component": "bluetooth", "severity": "HIGH"},
        reasoning="Check known issues database for existing tickets",
    ),
    ToolCall(
        tool_name=ToolName.GENERATE_REPORT,
        parameters={
            "title": "BT Disconnect Investigation Report",
            "findings": [],
            "recommendations": [],
            "priority": "HIGH",
        },
        reasoning="Generate final investigation report with all findings",
    ),
]


def _mock_plan(task: str) -> str:
    """Generate a deterministic investigation plan based on task keywords."""
    task_lower = task.lower()

    if any(w in task_lower for w in ["bt", "bluetooth", "disconnect", "reconnect"]):
        return (
            "Investigation Plan:\n"
            "1. Read the latest BT disconnect test report\n"
            "2. Analyze failure patterns and identify root causes\n"
            "3. Search technical documentation for known BT issues\n"
            "4. Query known issues database for open tickets\n"
            "5. Generate comprehensive investigation report"
        )
    elif any(w in task_lower for w in ["audio", "sound", "routing"]):
        return (
            "Investigation Plan:\n"
            "1. Read audio quality test report\n"
            "2. Analyze audio failures\n"
            "3. Search audio API documentation\n"
            "4. Generate audio investigation report"
        )
    else:
        return (
            "Investigation Plan:\n"
            "1. Read the latest test report\n"
            "2. Analyze detected failures\n"
            "3. Search relevant documentation\n"
            "4. Generate investigation report"
        )


def _mock_select_tools(state: AgentState) -> list[ToolCall]:
    """Select the next tool to call based on current state."""
    already_called = {r.tool_name for r in state.tool_results}
    task_lower = state.task.lower()

    # Determine which sequence to follow
    if any(w in task_lower for w in ["audio", "sound"]):
        sequence = [
            ToolCall(tool_name=ToolName.READ_TEST_REPORT, parameters={"report_type": "audio_quality"},
                     reasoning="Read audio test report"),
            ToolCall(tool_name=ToolName.ANALYZE_FAILURES, parameters={},
                     reasoning="Analyze audio failures"),
            ToolCall(tool_name=ToolName.SEARCH_DOCUMENTATION,
                     parameters={"query": "audio routing BT", "doc_type": "audio_api"},
                     reasoning="Search audio docs"),
            ToolCall(tool_name=ToolName.GENERATE_REPORT,
                     parameters={"title": "Audio Investigation Report", "findings": [],
                                 "recommendations": [], "priority": "HIGH"},
                     reasoning="Generate report"),
        ]
    else:
        sequence = _INVESTIGATION_SEQUENCE

    # Return next tool in sequence not yet called
    for tool_call in sequence:
        if tool_call.tool_name not in already_called:
            return [tool_call]

    return []  # All tools called


def _mock_synthesize(state: AgentState) -> str:
    """Generate a final answer from accumulated tool results."""
    parts = ["[OFFLINE MOCK AGENT] Investigation Complete\n"]

    report_result = next(
        (r for r in state.tool_results
         if r.tool_name == ToolName.READ_TEST_REPORT and r.success), None
    )
    analysis_result = next(
        (r for r in state.tool_results
         if r.tool_name == ToolName.ANALYZE_FAILURES and r.success), None
    )
    issues_result = next(
        (r for r in state.tool_results
         if r.tool_name == ToolName.GET_KNOWN_ISSUES and r.success), None
    )
    report_gen = next(
        (r for r in state.tool_results
         if r.tool_name == ToolName.GENERATE_REPORT and r.success), None
    )

    if report_result and report_result.output:
        rpt = report_result.output
        parts.append(
            f"**Test Report:** {rpt.get('test_name', 'Unknown')} — "
            f"Pass rate: {rpt.get('pass_rate', 0):.0f}% "
            f"({rpt.get('failed', 0)} failures)"
        )

    if analysis_result and analysis_result.output:
        analysis = analysis_result.output
        causes = analysis.get("root_causes", [])
        if causes:
            parts.append(f"\n**Root Causes Identified:** {len(causes)}")
            for c in causes[:2]:
                parts.append(f"  - {c['cause']} (confidence: {c['confidence']:.0%})")

        recs = analysis.get("recommendations", [])
        if recs:
            parts.append(f"\n**Top Recommendations:**")
            for r in recs[:3]:
                parts.append(f"  - {r}")

    if issues_result and issues_result.output:
        issues = issues_result.output
        open_count = issues.get("open_issues", 0)
        if open_count > 0:
            parts.append(f"\n**Open Known Issues:** {open_count} issues found in database")

    if report_gen and report_gen.output:
        parts.append(f"\n**Investigation report generated** — Priority: {report_gen.output.get('priority', 'HIGH')}")

    if len(parts) == 1:
        parts.append(
            "Task completed. All available tools have been executed. "
            "Review the execution trace for details."
        )

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Real LLM providers
# ---------------------------------------------------------------------------


def _gemini_plan(task: str, context: str = "") -> str:
    """Generate a plan using Gemini."""
    try:
        import google.generativeai as genai  # type: ignore
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise EnvironmentError("GEMINI_API_KEY not set")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            "gemini-1.5-flash",
            generation_config=genai.GenerationConfig(temperature=0.0, max_output_tokens=512),
        )
        prompt = (
            f"You are an AI engineering agent investigating automation test failures.\n"
            f"Task: {task}\n\n"
            f"Available tools: {[t.value for t in ToolName]}\n\n"
            f"Generate a numbered investigation plan (5 steps max). "
            f"Be specific about which tools to use and why."
        )
        return model.generate_content(prompt).text.strip()
    except Exception as exc:
        logger.warning("Gemini plan failed, using mock: %s", exc)
        return _mock_plan(task)


def _gemini_select_tools(state: AgentState) -> list[ToolCall]:
    """Use Gemini to select the next tool call."""
    try:
        import google.generativeai as genai  # type: ignore
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise EnvironmentError("GEMINI_API_KEY not set")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            "gemini-1.5-flash",
            generation_config=genai.GenerationConfig(temperature=0.0, max_output_tokens=512),
        )

        already_called = [r.tool_name.value for r in state.tool_results]
        context_summary = json.dumps(
            {k: str(v)[:200] for k, v in state.context.items()}, indent=2
        )[:800]

        prompt = (
            f"Task: {state.task}\n"
            f"Plan: {state.plan}\n"
            f"Tools already called: {already_called}\n"
            f"Context so far: {context_summary}\n\n"
            f"Available tools: {[t.value for t in ToolName]}\n\n"
            f"Select the NEXT tool to call. Respond with valid JSON only:\n"
            f'{{"tool_name": "...", "parameters": {{...}}, "reasoning": "..."}}\n'
            f"If investigation is complete, respond: {{}}"
        )
        response = model.generate_content(prompt).text.strip()
        # Extract JSON
        match = re.search(r"\{.*\}", response, re.DOTALL)
        if match:
            data = json.loads(match.group())
            if not data:
                return []
            return [ToolCall(
                tool_name=ToolName(data["tool_name"]),
                parameters=data.get("parameters", {}),
                reasoning=data.get("reasoning", ""),
            )]
        return []
    except Exception as exc:
        logger.warning("Gemini tool selection failed, using mock: %s", exc)
        return _mock_select_tools(state)


def _gemini_synthesize(state: AgentState) -> str:
    """Use Gemini to synthesize a final answer."""
    try:
        import google.generativeai as genai  # type: ignore
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise EnvironmentError("GEMINI_API_KEY not set")
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel(
            "gemini-1.5-flash",
            generation_config=genai.GenerationConfig(temperature=0.0, max_output_tokens=1024),
        )

        results_summary = []
        for r in state.tool_results:
            if r.success:
                results_summary.append(
                    f"Tool: {r.tool_name.value}\nOutput: {json.dumps(r.output)[:400]}"
                )

        prompt = (
            f"Task: {state.task}\n\n"
            f"Tool Results:\n{'---\n'.join(results_summary[:5])}\n\n"
            f"Provide a comprehensive engineering investigation answer. "
            f"Include root causes, evidence, and actionable recommendations."
        )
        return model.generate_content(prompt).text.strip()
    except Exception as exc:
        logger.warning("Gemini synthesis failed, using mock: %s", exc)
        return _mock_synthesize(state)


# ---------------------------------------------------------------------------
# Public LLM interface
# ---------------------------------------------------------------------------


class LLMProvider:
    """Unified LLM interface for the agent workflow."""

    def __init__(self, provider: str = "mock") -> None:
        self.provider = provider.lower()
        logger.info("LLMProvider: %s", self.provider)

    def plan(self, state: AgentState) -> str:
        """Generate investigation plan from task."""
        if self.provider == "mock":
            return _mock_plan(state.task)
        elif self.provider in ("gemini",):
            return _gemini_plan(state.task)
        else:
            return _mock_plan(state.task)

    def select_tools(self, state: AgentState) -> list[ToolCall]:
        """Select the next tool(s) to call."""
        if self.provider == "mock":
            return _mock_select_tools(state)
        elif self.provider in ("gemini",):
            return _gemini_select_tools(state)
        else:
            return _mock_select_tools(state)

    def synthesize(self, state: AgentState) -> str:
        """Synthesize final answer from accumulated tool results."""
        if self.provider == "mock":
            return _mock_synthesize(state)
        elif self.provider in ("gemini",):
            return _gemini_synthesize(state)
        else:
            return _mock_synthesize(state)
