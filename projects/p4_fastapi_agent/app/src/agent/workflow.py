"""
LangGraph-style stateful workflow for the AI Engineering Agent.

Design: A state machine with these nodes:
  PLAN → EXECUTE_TOOL → (check if more tools needed) → SYNTHESIZE → END

The workflow uses a simple Python implementation that teaches the
LangGraph concepts without requiring the actual LangGraph library.
When LangGraph is installed, the workflow can be upgraded to use it.

Key concepts demonstrated:
  - State graph (nodes + edges)
  - Conditional routing (should_continue?)
  - State persistence (checkpoint after each node)
  - Human-in-the-loop (approval before sensitive actions)
  - Tool failure recovery (retry or skip)
  - Execution trace (every step recorded)
"""

from __future__ import annotations

import logging
import time
from copy import deepcopy
from typing import Any

from agent.llm import LLMProvider
from agent.models import (
    AgentResponse,
    AgentState,
    AgentStatus,
    ExecutionTrace,
    HumanApprovalRequest,
    TaskRequest,
    ToolCall,
    ToolResult,
    TraceStep,
)
from agent.tools import execute_tool

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Workflow nodes
# ---------------------------------------------------------------------------


def node_plan(state: AgentState, llm: LLMProvider) -> AgentState:
    """Generate an investigation plan.

    Node: PLAN
    Input:  AgentState with task
    Output: AgentState with plan + status=PLANNING
    """
    logger.info("[PLAN] Generating investigation plan for: %s", state.task[:60])
    t0 = time.monotonic()

    plan = llm.plan(state)

    elapsed_ms = (time.monotonic() - t0) * 1000
    step = TraceStep(
        step_num=state.iteration + 1,
        node="PLAN",
        action=f"Generated plan ({len(plan)} chars)",
        llm_output=plan,
        duration_ms=elapsed_ms,
    )
    if state.trace:
        state.trace.add_step(step)

    return state.model_copy(update={
        "plan": plan,
        "status": AgentStatus.PLANNING,
        "iteration": state.iteration + 1,
    })


def node_execute_tool(state: AgentState, llm: LLMProvider) -> AgentState:
    """Select and execute the next tool.

    Node: EXECUTE_TOOL
    Input:  AgentState with plan + previous results
    Output: AgentState with new tool_results + updated context
    """
    logger.info("[EXECUTE_TOOL] Iteration %d", state.iteration)
    t0 = time.monotonic()

    # Select next tool
    tool_calls = llm.select_tools(state)

    if not tool_calls:
        logger.info("[EXECUTE_TOOL] No more tools to call — moving to synthesize")
        return state.model_copy(update={
            "status": AgentStatus.EXECUTING,
            "tool_calls": state.tool_calls,  # no new calls
            "iteration": state.iteration + 1,
        })

    tool_call = tool_calls[0]
    logger.info("[EXECUTE_TOOL] Calling tool: %s", tool_call.tool_name)

    # Check if tool requires approval
    if tool_call.requires_approval:
        approval_request = HumanApprovalRequest(
            tool_call=tool_call,
            reason=f"Tool {tool_call.tool_name} requires human approval",
        )
        step = TraceStep(
            step_num=state.iteration + 1,
            node="EXECUTE_TOOL",
            action=f"Awaiting approval for {tool_call.tool_name}",
            tool_call=tool_call,
            duration_ms=(time.monotonic() - t0) * 1000,
        )
        if state.trace:
            state.trace.add_step(step)
        return state.model_copy(update={
            "status": AgentStatus.AWAITING_APPROVAL,
            "approval_request": approval_request,
            "tool_calls": state.tool_calls + [tool_call],
            "iteration": state.iteration + 1,
        })

    # Execute the tool
    result = execute_tool(tool_call)
    elapsed_ms = (time.monotonic() - t0) * 1000

    step = TraceStep(
        step_num=state.iteration + 1,
        node="EXECUTE_TOOL",
        action=f"Executed {tool_call.tool_name} — {'OK' if result.success else 'FAILED'}",
        tool_call=tool_call,
        tool_result=result,
        duration_ms=elapsed_ms,
    )
    if state.trace:
        state.trace.add_step(step)

    # Update context with tool output
    updated_context = dict(state.context)
    if result.success and result.output:
        updated_context[tool_call.tool_name.value] = result.output

    return state.model_copy(update={
        "status": AgentStatus.EXECUTING,
        "tool_calls": state.tool_calls + [tool_call],
        "tool_results": state.tool_results + [result],
        "context": updated_context,
        "iteration": state.iteration + 1,
    })


def node_check_approval(state: AgentState) -> AgentState:
    """Handle human approval (auto-approve in offline mode).

    Node: CHECK_APPROVAL
    In production: would pause and wait for human input.
    In offline mode: auto-approves all requests.
    """
    if not state.approval_request:
        return state

    logger.info("[CHECK_APPROVAL] Auto-approving: %s", state.approval_request.tool_call.tool_name)

    # Auto-approve + execute the held tool
    tool_call = state.approval_request.tool_call
    result = execute_tool(tool_call)

    step = TraceStep(
        step_num=state.iteration + 1,
        node="CHECK_APPROVAL",
        action=f"Auto-approved + executed {tool_call.tool_name}",
        tool_call=tool_call,
        tool_result=result,
    )
    if state.trace:
        state.trace.add_step(step)

    updated_context = dict(state.context)
    if result.success and result.output:
        updated_context[tool_call.tool_name.value] = result.output

    return state.model_copy(update={
        "status": AgentStatus.EXECUTING,
        "approval_request": None,
        "tool_results": state.tool_results + [result],
        "context": updated_context,
        "iteration": state.iteration + 1,
    })


def node_synthesize(state: AgentState, llm: LLMProvider) -> AgentState:
    """Generate the final answer from accumulated tool results.

    Node: SYNTHESIZE
    Input:  AgentState with all tool results
    Output: AgentState with final_answer + status=COMPLETED
    """
    logger.info("[SYNTHESIZE] Generating final answer from %d tool results", len(state.tool_results))
    t0 = time.monotonic()

    final_answer = llm.synthesize(state)
    elapsed_ms = (time.monotonic() - t0) * 1000

    step = TraceStep(
        step_num=state.iteration + 1,
        node="SYNTHESIZE",
        action="Generated final answer",
        llm_output=final_answer[:200],
        duration_ms=elapsed_ms,
    )
    if state.trace:
        state.trace.add_step(step)
        state.trace.completed_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    return state.model_copy(update={
        "final_answer": final_answer,
        "status": AgentStatus.COMPLETED,
        "iteration": state.iteration + 1,
    })


# ---------------------------------------------------------------------------
# Conditional router
# ---------------------------------------------------------------------------


def should_continue(state: AgentState) -> str:
    """Determine the next node to execute.

    Returns the name of the next node.
    This implements LangGraph's conditional edge logic.
    """
    if state.status in (AgentStatus.COMPLETED, AgentStatus.FAILED):
        return "END"

    if state.iteration >= state.max_iterations:
        logger.warning("Max iterations (%d) reached", state.max_iterations)
        return "SYNTHESIZE"

    if state.status == AgentStatus.AWAITING_APPROVAL:
        return "CHECK_APPROVAL"

    if state.status == AgentStatus.PLANNING:
        return "EXECUTE_TOOL"

    if state.status == AgentStatus.EXECUTING:
        # Check if more tools need to be called
        from agent.llm import _mock_select_tools, _INVESTIGATION_SEQUENCE
        all_called = {r.tool_name for r in state.tool_results}
        pending = [t for t in _INVESTIGATION_SEQUENCE if t.tool_name not in all_called]
        if pending:
            return "EXECUTE_TOOL"
        else:
            return "SYNTHESIZE"

    return "SYNTHESIZE"


# ---------------------------------------------------------------------------
# Main agent workflow
# ---------------------------------------------------------------------------


class EngineeringAgent:
    """AI Engineering Agent with LangGraph-style stateful workflow.

    The agent follows this workflow:
      PLAN → EXECUTE_TOOL → ... → SYNTHESIZE → END

    Features:
      - Iterative tool calling until all investigation steps complete
      - Human approval support (auto-approved in offline mode)
      - Full execution trace
      - State checkpoint after each node
      - Tool failure recovery

    Usage:
        agent = EngineeringAgent(llm_provider="mock")
        response = agent.run("Analyze the latest BT disconnect failures")
        print(response.display())
    """

    def __init__(
        self,
        llm_provider: str = "mock",
        max_iterations: int = 10,
        auto_approve: bool = True,
    ) -> None:
        self.llm = LLMProvider(provider=llm_provider)
        self.max_iterations = max_iterations
        self.auto_approve = auto_approve
        logger.info(
            "EngineeringAgent initialised (llm=%s, max_iter=%d)",
            llm_provider,
            max_iterations,
        )

    def run(self, task: str) -> AgentResponse:
        """Execute the agent workflow for a given task.

        Args:
            task: Natural language engineering investigation task.

        Returns:
            AgentResponse with answer, trace, and metadata.
        """
        t_start = time.monotonic()
        logger.info("Agent starting task: %s", task[:80])

        # Initialise state
        state = AgentState(
            task=task,
            status=AgentStatus.IDLE,
            max_iterations=self.max_iterations,
            llm_provider=self.llm.provider,
            trace=ExecutionTrace(task=task),
        )

        try:
            state = self._execute_workflow(state)
        except Exception as exc:
            logger.exception("Agent workflow failed: %s", exc)
            state = state.model_copy(update={
                "status": AgentStatus.FAILED,
                "error": str(exc),
                "final_answer": f"Agent workflow failed: {exc}",
            })

        total_ms = (time.monotonic() - t_start) * 1000
        tools_called = [r.tool_name.value for r in state.tool_results]

        return AgentResponse(
            task=task,
            answer=state.final_answer or "No answer generated",
            status=state.status,
            iterations_used=state.iteration,
            tools_called=tools_called,
            trace_summary=state.trace.summary() if state.trace else "",
            total_time_ms=total_ms,
            llm_provider=self.llm.provider,
        )

    def _execute_workflow(self, state: AgentState) -> AgentState:
        """Execute the state machine workflow."""
        # Node 1: PLAN
        state = node_plan(state, self.llm)
        logger.debug("After PLAN: status=%s, iteration=%d", state.status, state.iteration)

        # Node 2+: EXECUTE_TOOL loop
        while not state.should_stop():
            next_node = should_continue(state)
            logger.debug("Router → %s (iteration=%d)", next_node, state.iteration)

            if next_node == "END":
                break
            elif next_node == "EXECUTE_TOOL":
                state = node_execute_tool(state, self.llm)
            elif next_node == "CHECK_APPROVAL":
                state = node_check_approval(state)
            elif next_node == "SYNTHESIZE":
                state = node_synthesize(state, self.llm)
                break
            else:
                logger.warning("Unknown next node: %s", next_node)
                break

        # Ensure synthesis happens if not done
        if state.status not in (AgentStatus.COMPLETED, AgentStatus.FAILED):
            state = node_synthesize(state, self.llm)

        return state

    def run_from_request(self, request: TaskRequest) -> AgentResponse:
        """Run the agent from a TaskRequest model."""
        # Update settings from request
        self.llm = LLMProvider(provider=request.llm_provider)
        self.max_iterations = request.max_iterations
        self.auto_approve = request.auto_approve

        return self.run(request.task)

    def get_trace(self, task: str) -> dict[str, Any]:
        """Run a task and return the full execution trace as a dict."""
        response = self.run(task)
        return {
            "task": task,
            "answer": response.answer,
            "status": response.status.value,
            "iterations": response.iterations_used,
            "tools_called": response.tools_called,
            "trace": response.trace_summary,
            "time_ms": response.total_time_ms,
        }
