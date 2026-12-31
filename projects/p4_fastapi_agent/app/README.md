# AI Engineering Agent

Part of the **AI Engineering Masterclass** — Portfolio Project P4.

A tool-using AI Engineering Agent that investigates automation test failures using a LangGraph-style stateful workflow. Features iterative tool calling, human-in-the-loop approval, execution traces, and an MCP-compatible local tool server. **Works fully offline — no API key required.**

## Quick Start (Offline)

```bash
cd projects/p4_fastapi_agent/app

# Create virtual environment
uv venv && source .venv/bin/activate   # Linux/WSL2

# Install core dependencies (no API key needed)
uv pip install pydantic python-dotenv pytest

# Run the offline demo
python -m agent.cli --demo

# Ask a specific task
python -m agent.cli --task "Analyze the latest BT disconnect failures and identify root causes"

# Show execution trace
python -m agent.cli --task "What BT issues are known?" --trace

# JSON output
python -m agent.cli --task "Query failed tests" --json-output

# Run tests
python -m pytest tests/ -v
```

## Agent Workflow

```
User Task → PLAN → EXECUTE_TOOL (loop) → SYNTHESIZE → END
                 ↗ CHECK_APPROVAL (if requires_approval=True)
```

## Source Structure

```
app/
├── src/agent/
│   ├── __init__.py    # Package exports
│   ├── models.py      # AgentState, ToolCall, ToolResult, ExecutionTrace
│   ├── tools.py       # 6 tools + execute_tool dispatcher
│   ├── llm.py         # MOCK (offline) + Gemini LLM provider
│   ├── workflow.py    # State machine nodes + EngineeringAgent
│   ├── cli.py         # Command-line interface
│   └── mcp_server.py  # MCP-compatible local tool server
├── tests/
│   └── test_agent.py  # 50+ unit + integration tests
├── data/
│   └── test_report_bt_disconnect.json
├── pyproject.toml
└── .env.example
```

## Available Tools

| Tool | Description |
|------|-------------|
| read_test_report | Read synthetic BT/audio test reports |
| analyze_failures | Root cause analysis with confidence scores |
| search_documentation | Search local engineering docs |
| query_test_results | Query test results dataset |
| get_known_issues | Known issues database |
| generate_report | Generate investigation report |

## MCP Server

Run the MCP server for integration with Claude Desktop or VS Code Copilot:

```bash
# Start MCP server
python -m agent.mcp_server 8001

# Test connection
python -c "
from agent.mcp_server import MCPToolClient
client = MCPToolClient('http://localhost:8001')
print([t['name'] for t in client.list_tools()])
"
```

## Running Tests

```bash
uv pip install pytest
python -m pytest tests/ -v
python -m pytest tests/ --cov=agent --cov-report=term-missing
```

## Learning Resources

This project is part of the AI Engineering Masterclass. The full educational workbook:
`projects/p4_fastapi_agent/README.html`

Includes: Architecture docs, 8 guided labs, 3-level exercises, debugging guide, testing strategy, 11+ interview Q&As.
