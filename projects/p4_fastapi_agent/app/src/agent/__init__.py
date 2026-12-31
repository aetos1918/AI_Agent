"""
AI Engineering Agent — P4
==========================
A tool-using AI agent for analyzing synthetic automation test results.

Built with a LangGraph-style stateful workflow. Works fully offline
with MOCK LLM responses and synthetic datasets.

Modules:
    models    - Pydantic state and tool models
    tools     - Tool implementations (read reports, analyze, search, query)
    workflow  - LangGraph-style state machine workflow
    llm       - MOCK + real LLM providers
    mcp_server - MCP-compatible local tool server
    cli       - Command-line interface

Usage (offline, no API key):
    python -m agent.cli --task "Analyze the latest test report for failures"
    python -m agent.cli --task "What caused the BT disconnections?" --demo
"""

from agent.models import AgentState, TaskRequest, AgentResponse, ToolCall, ToolResult
from agent.workflow import EngineeringAgent

__version__ = "1.0.0"
__all__ = [
    "AgentState",
    "TaskRequest",
    "AgentResponse",
    "ToolCall",
    "ToolResult",
    "EngineeringAgent",
]
