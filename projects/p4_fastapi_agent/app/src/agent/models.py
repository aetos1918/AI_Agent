"""
Data models for the AI Engineering Agent.

Design: Pydantic v2 models define the state contract for every node
in the LangGraph workflow. The AgentState is the single source of
truth — every node reads from it and returns a partial update.

Key design decisions:
  - AgentState is immutable between nodes (each node returns a delta)
  - ToolCall and ToolResult are separate to support async tool execution
  - ExecutionTrace records every step for debugging and audit
  - HumanApprovalRequest enables human-in-the-loop for sensitive actions
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class AgentStatus(str, Enum):
    """Current agent execution status."""
    IDLE = "idle"
    PLANNING = "planning"
    EXECUTING = "executing"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"


class ToolName(str, Enum):
    """Available tool names the agent can call."""
    READ_TEST_REPORT = "read_test_report"
    ANALYZE_FAILURES = "analyze_failures"
    SEARCH_DOCUMENTATION = "search_documentation"
    QUERY_TEST_RESULTS = "query_test_results"
    GENERATE_REPORT = "generate_report"
    GET_KNOWN_ISSUES = "get_known_issues"


class NodeName(str, Enum):
    """LangGraph workflow node names."""
    PLAN = "plan"
    EXECUTE_TOOL = "execute_tool"
    CHECK_APPROVAL = "check_approval"
    SYNTHESIZE = "synthesize"
    END = "end"


# ---------------------------------------------------------------------------
# Tool models
# ---------------------------------------------------------------------------


class ToolCall(BaseModel):
    """A tool invocation request from the LLM."""

    tool_name: ToolName
    parameters: dict[str, Any] = Field(default_factory=dict)
    reasoning: str = Field(
        default="",
        description="LLM's reasoning for why this tool is needed",
    )
    requires_approval: bool = Field(
        default=False,
        description="Whether human approval is required before execution",
    )


class ToolResult(BaseModel):
    """Result returned by a tool execution."""

    tool_name: ToolName
    success: bool
    output: Any = None
    error: str = ""
    execution_time_ms: float = 0.0

    def __str__(self) -> str:
        if self.success:
            return f"{self.tool_name}: {str(self.output)[:200]}"
        return f"{self.tool_name} FAILED: {self.error}"


# ---------------------------------------------------------------------------
# Execution trace
# ---------------------------------------------------------------------------


class TraceStep(BaseModel):
    """A single step in the agent execution trace."""

    step_num: int
    node: str
    action: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    tool_call: ToolCall | None = None
    tool_result: ToolResult | None = None
    llm_output: str = ""
    duration_ms: float = 0.0


class ExecutionTrace(BaseModel):
    """Full execution trace for one agent run."""

    task: str
    steps: list[TraceStep] = Field(default_factory=list)
    started_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: str = ""
    total_steps: int = 0

    def add_step(self, step: TraceStep) -> None:
        self.steps.append(step)
        self.total_steps = len(self.steps)

    def summary(self) -> str:
        lines = [f"Task: {self.task}", f"Steps: {self.total_steps}"]
        for s in self.steps:
            lines.append(f"  [{s.step_num}] {s.node}: {s.action}")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Human approval
# ---------------------------------------------------------------------------


class HumanApprovalRequest(BaseModel):
    """Request for human approval before executing a sensitive action."""

    tool_call: ToolCall
    reason: str
    approved: bool | None = None  # None = pending
    reviewer_note: str = ""


# ---------------------------------------------------------------------------
# Core agent state (LangGraph state graph node)
# ---------------------------------------------------------------------------


class AgentState(BaseModel):
    """The complete state of the agent.

    Every LangGraph node receives this state and returns a partial update.
    The workflow engine merges the update with the existing state.

    State fields:
      - task: The original user task (never changes)
      - status: Current execution status
      - plan: LLM-generated investigation plan
      - tool_calls: Tools the LLM wants to call
      - tool_results: Results of executed tools
      - context: Accumulated findings from tools
      - final_answer: The agent's synthesised response
      - trace: Full execution trace for debugging
      - iteration: Current iteration count (prevents infinite loops)
      - max_iterations: Safety limit
      - approval_request: Pending human approval (if any)
      - error: Last error message
    """

    task: str
    status: AgentStatus = AgentStatus.IDLE
    plan: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)
    tool_results: list[ToolResult] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)
    final_answer: str = ""
    trace: ExecutionTrace | None = None
    iteration: int = 0
    max_iterations: int = 10
    approval_request: HumanApprovalRequest | None = None
    error: str = ""
    llm_provider: str = "mock"

    def should_stop(self) -> bool:
        """Return True if the workflow should terminate."""
        if self.iteration >= self.max_iterations:
            return True
        if self.status in (AgentStatus.COMPLETED, AgentStatus.FAILED):
            return True
        return False


# ---------------------------------------------------------------------------
# API request/response models
# ---------------------------------------------------------------------------


class TaskRequest(BaseModel):
    """Input to the agent CLI or API."""

    task: str = Field(
        min_length=5,
        max_length=2000,
        description="Natural language engineering task",
    )
    llm_provider: str = Field(
        default="mock",
        description="LLM provider: mock, gemini, groq, openai",
    )
    max_iterations: int = Field(default=10, ge=1, le=20)
    auto_approve: bool = Field(
        default=True,
        description="Auto-approve human approval requests (False = interactive mode)",
    )


class AgentResponse(BaseModel):
    """Final response from the agent."""

    task: str
    answer: str
    status: AgentStatus
    iterations_used: int
    tools_called: list[str] = Field(default_factory=list)
    trace_summary: str = ""
    total_time_ms: float = 0.0
    llm_provider: str = ""

    def display(self) -> str:
        lines = [
            "=" * 60,
            f"Task: {self.task}",
            "=" * 60,
            f"Answer:\n{self.answer}",
            "",
            f"Status: {self.status.value}",
            f"Iterations: {self.iterations_used}",
            f"Tools used: {', '.join(self.tools_called) or 'none'}",
            f"Time: {self.total_time_ms:.0f}ms",
            "=" * 60,
        ]
        return "\n".join(lines)
