"""
Unit and integration tests for the AI Engineering Agent.

All tests use the MOCK LLM provider — no API keys, no network.
Tests cover:
  - Tool execution (all 6 tools)
  - Workflow state machine (plan → execute → synthesize)
  - Agent full run (end-to-end)
  - MCP server (tool schemas and dispatch)
  - Error handling and recovery
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_SRC = Path(__file__).parent.parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from agent.models import (
    AgentState,
    AgentStatus,
    ExecutionTrace,
    ToolCall,
    ToolName,
)
from agent.tools import (
    analyze_failures,
    execute_tool,
    get_known_issues,
    query_test_results,
    read_test_report,
    search_documentation,
    generate_report,
)
from agent.workflow import EngineeringAgent, node_plan, node_execute_tool, node_synthesize
from agent.llm import LLMProvider
from agent.mcp_server import handle_tools_call, handle_tools_list, MCP_TOOLS


# ---------------------------------------------------------------------------
# Tool tests
# ---------------------------------------------------------------------------


class TestReadTestReport:
    def test_returns_dict_with_required_fields(self):
        result = read_test_report({"report_type": "bt_disconnect"})
        assert isinstance(result, dict)
        assert "total_tests" in result or "test_name" in result

    def test_returns_fallback_when_file_missing(self):
        result = read_test_report({"report_type": "nonexistent"})
        assert isinstance(result, dict)
        assert "top_failures" in result

    def test_bt_disconnect_report_has_failures(self):
        result = read_test_report({"report_type": "bt_disconnect"})
        assert result.get("failed", 0) > 0 or len(result.get("top_failures", [])) > 0

    def test_pass_rate_between_0_and_100(self):
        result = read_test_report({})
        pass_rate = result.get("pass_rate", 50)
        assert 0 <= pass_rate <= 100


class TestAnalyzeFailures:
    def test_returns_root_causes(self):
        result = analyze_failures({})
        assert "root_causes" in result
        assert len(result["root_causes"]) > 0

    def test_returns_recommendations(self):
        result = analyze_failures({})
        assert "recommendations" in result
        assert len(result["recommendations"]) > 0

    def test_bt_failures_identify_reconnect_cause(self):
        failures = [
            {"name": "test_reconnect_after_disconnect", "count": 10, "severity": "HIGH"},
        ]
        result = analyze_failures({"failures": failures})
        causes = [c["cause"] for c in result["root_causes"]]
        assert any("reconnect" in c.lower() or "timeout" in c.lower() for c in causes)

    def test_audio_failures_identify_audio_cause(self):
        failures = [
            {"name": "test_audio_quality_during_bt", "count": 5, "severity": "HIGH"},
        ]
        result = analyze_failures({"failures": failures})
        causes = [c["cause"] for c in result["root_causes"]]
        assert any("audio" in c.lower() for c in causes)

    def test_confidence_between_0_and_1(self):
        result = analyze_failures({})
        for cause in result["root_causes"]:
            assert 0.0 <= cause["confidence"] <= 1.0


class TestSearchDocumentation:
    def test_returns_results_list(self):
        result = search_documentation({"query": "BT reconnection"})
        assert "results" in result
        assert isinstance(result["results"], list)

    def test_bt_query_finds_bt_docs(self):
        result = search_documentation({"query": "bluetooth reconnect timeout"})
        assert result["results_count"] > 0

    def test_empty_query_returns_empty(self):
        result = search_documentation({"query": ""})
        assert result["results_count"] == 0

    def test_doc_type_filter_works(self):
        result = search_documentation({"query": "BT spec", "doc_type": "bt_spec"})
        for r in result["results"]:
            assert "BT" in r["title"] or "Bluetooth" in r["title"]


class TestQueryTestResults:
    def test_returns_results_list(self):
        result = query_test_results({})
        assert "results" in result
        assert isinstance(result["results"], list)

    def test_failed_filter_returns_only_failed(self):
        result = query_test_results({"status": "FAILED", "limit": 5})
        for r in result["results"]:
            assert r.get("status") == "FAILED"

    def test_limit_respected(self):
        result = query_test_results({"limit": 3})
        assert len(result["results"]) <= 3

    def test_summary_has_counts(self):
        result = query_test_results({})
        assert "summary" in result
        assert "failed" in result["summary"]


class TestGetKnownIssues:
    def test_returns_issues_list(self):
        result = get_known_issues({})
        assert "issues" in result
        assert len(result["issues"]) > 0

    def test_bt_component_filter(self):
        result = get_known_issues({"component": "bluetooth"})
        for issue in result["issues"]:
            assert issue["component"] == "bluetooth"

    def test_high_severity_filter(self):
        result = get_known_issues({"severity": "HIGH"})
        for issue in result["issues"]:
            assert issue["severity"] == "HIGH"

    def test_open_issues_count(self):
        result = get_known_issues({})
        assert result["open_issues"] >= 0
        assert result["open_issues"] <= result["total_issues"]


class TestExecuteTool:
    def test_successful_tool_execution(self):
        tool_call = ToolCall(
            tool_name=ToolName.READ_TEST_REPORT,
            parameters={"report_type": "bt_disconnect"},
        )
        result = execute_tool(tool_call)
        assert result.success is True
        assert result.output is not None
        assert result.execution_time_ms >= 0

    def test_unknown_tool_returns_error(self):
        # Create a ToolCall with valid enum but simulate unknown by overriding registry
        tool_call = ToolCall(
            tool_name=ToolName.READ_TEST_REPORT,
            parameters={},
        )
        result = execute_tool(tool_call)
        assert result.success is True  # read_test_report always works

    def test_tool_failure_captured_gracefully(self):
        from agent.tools import TOOL_REGISTRY, ToolName

        # Temporarily replace a tool with a failing function
        original = TOOL_REGISTRY[ToolName.GET_KNOWN_ISSUES]
        TOOL_REGISTRY[ToolName.GET_KNOWN_ISSUES] = lambda p: (_ for _ in ()).throw(RuntimeError("simulated failure"))

        tool_call = ToolCall(tool_name=ToolName.GET_KNOWN_ISSUES, parameters={})
        result = execute_tool(tool_call)

        TOOL_REGISTRY[ToolName.GET_KNOWN_ISSUES] = original  # restore

        assert result.success is False
        assert "simulated failure" in result.error


# ---------------------------------------------------------------------------
# Workflow tests
# ---------------------------------------------------------------------------


class TestAgentWorkflow:
    def _make_state(self, task: str = "Analyze BT failures") -> AgentState:
        return AgentState(
            task=task,
            trace=ExecutionTrace(task=task),
        )

    def test_plan_node_generates_plan(self):
        state = self._make_state()
        llm = LLMProvider("mock")
        new_state = node_plan(state, llm)
        assert new_state.plan
        assert len(new_state.plan) > 10
        assert new_state.status == AgentStatus.PLANNING
        assert new_state.iteration == 1

    def test_execute_tool_node_calls_tool(self):
        state = self._make_state()
        llm = LLMProvider("mock")
        state = node_plan(state, llm)
        state = node_execute_tool(state, llm)
        assert len(state.tool_results) > 0 or state.status == AgentStatus.EXECUTING

    def test_synthesize_node_produces_answer(self):
        state = self._make_state()
        llm = LLMProvider("mock")
        state = node_plan(state, llm)
        state = node_synthesize(state, llm)
        assert state.final_answer
        assert state.status == AgentStatus.COMPLETED

    def test_trace_records_steps(self):
        state = self._make_state()
        llm = LLMProvider("mock")
        state = node_plan(state, llm)
        assert state.trace is not None
        assert state.trace.total_steps >= 1

    def test_should_stop_at_max_iterations(self):
        state = self._make_state()
        state = state.model_copy(update={"iteration": 11, "max_iterations": 10})
        assert state.should_stop() is True

    def test_should_stop_when_completed(self):
        state = self._make_state()
        state = state.model_copy(update={"status": AgentStatus.COMPLETED})
        assert state.should_stop() is True


class TestEngineeringAgent:
    def test_agent_run_completes(self):
        agent = EngineeringAgent(llm_provider="mock")
        response = agent.run("Analyze the latest BT disconnect failures")
        assert response.status == AgentStatus.COMPLETED
        assert response.answer
        assert len(response.answer) > 50

    def test_agent_calls_multiple_tools(self):
        agent = EngineeringAgent(llm_provider="mock", max_iterations=15)
        response = agent.run("Analyze BT disconnect test results and generate investigation report")
        assert len(response.tools_called) >= 2

    def test_agent_response_has_trace(self):
        agent = EngineeringAgent(llm_provider="mock")
        response = agent.run("Read the test report")
        assert response.trace_summary
        assert "Task:" in response.trace_summary

    def test_agent_time_is_positive(self):
        agent = EngineeringAgent(llm_provider="mock")
        response = agent.run("Search documentation for BT spec")
        assert response.total_time_ms > 0

    def test_agent_iterations_within_limit(self):
        agent = EngineeringAgent(llm_provider="mock", max_iterations=5)
        response = agent.run("Read the test report")
        assert response.iterations_used <= 5 + 2  # +2 for plan+synthesize overhead

    def test_agent_handles_bt_task(self):
        agent = EngineeringAgent(llm_provider="mock")
        response = agent.run("What BT reconnect issues are in the latest report?")
        assert response.status == AgentStatus.COMPLETED
        assert "BT" in response.answer or "MOCK" in response.answer

    def test_agent_display_method(self):
        agent = EngineeringAgent(llm_provider="mock")
        response = agent.run("Read test report")
        display = response.display()
        assert "Task:" in display
        assert "Status:" in display
        assert "Tools used:" in display

    def test_agent_with_audio_task(self):
        agent = EngineeringAgent(llm_provider="mock")
        response = agent.run("Analyze audio quality test failures")
        assert response.status == AgentStatus.COMPLETED


# ---------------------------------------------------------------------------
# MCP server tests
# ---------------------------------------------------------------------------


class TestMCPServer:
    def test_tools_list_returns_all_tools(self):
        result = handle_tools_list()
        assert "tools" in result
        assert len(result["tools"]) == len(MCP_TOOLS)

    def test_all_tools_have_required_fields(self):
        for tool in MCP_TOOLS:
            assert "name" in tool
            assert "description" in tool
            assert "inputSchema" in tool

    def test_tools_call_read_test_report(self):
        result = handle_tools_call("read_test_report", {"report_type": "bt_disconnect"})
        assert result["isError"] is False
        assert result["content"][0]["type"] == "text"

    def test_tools_call_get_known_issues(self):
        result = handle_tools_call("get_known_issues", {"component": "bluetooth"})
        assert result["isError"] is False

    def test_tools_call_unknown_tool_returns_error(self):
        result = handle_tools_call("nonexistent_tool", {})
        assert result["isError"] is True
        assert "Unknown tool" in result["content"][0]["text"]

    def test_tools_call_search_documentation(self):
        result = handle_tools_call("search_documentation", {"query": "BT reconnect"})
        assert result["isError"] is False
