"""
MCP-compatible local tool server for the AI Engineering Agent.

This implements the Model Context Protocol (MCP) pattern using a simple
HTTP server. In production, you would use the official MCP Python SDK.
Here we implement the core concept: a server that exposes tools as
JSON-RPC endpoints that an MCP client (e.g., Claude Desktop) can discover
and call.

MCP Protocol basics:
  - Tools are described with JSON schemas
  - The server responds to: tools/list and tools/call
  - Each tool has: name, description, inputSchema

This server can be run standalone:
    python -m agent.mcp_server  (runs on port 8001)

Or integrated into the agent workflow as a tool provider.
"""

from __future__ import annotations

import json
import logging
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

from agent.tools import (
    analyze_failures,
    execute_tool,
    get_known_issues,
    query_test_results,
    read_test_report,
    search_documentation,
)
from agent.models import ToolCall, ToolName

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# MCP Tool Schemas (JSON Schema format)
# ---------------------------------------------------------------------------


MCP_TOOLS = [
    {
        "name": "read_test_report",
        "description": "Read a synthetic engineering test report from local data files. Returns test results, failure counts, and pass rate.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "report_type": {
                    "type": "string",
                    "enum": ["bt_disconnect", "audio_quality", "connection", "latest"],
                    "description": "Type of test report to read",
                    "default": "bt_disconnect",
                },
                "report_id": {
                    "type": "string",
                    "description": "Optional report ID (defaults to latest)",
                },
            },
            "required": [],
        },
    },
    {
        "name": "analyze_failures",
        "description": "Analyze test failures and identify root cause hypotheses with confidence scores and recommendations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "failures": {
                    "type": "array",
                    "description": "List of failure objects from read_test_report",
                    "items": {"type": "object"},
                },
                "context": {
                    "type": "string",
                    "description": "Optional additional context for analysis",
                },
            },
            "required": [],
        },
    },
    {
        "name": "search_documentation",
        "description": "Search local engineering documentation (BT specs, audio API, test framework) for relevant technical information.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query string",
                },
                "doc_type": {
                    "type": "string",
                    "enum": ["bt_spec", "audio_api", "test_framework", "all"],
                    "description": "Filter by documentation type",
                    "default": "all",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "query_test_results",
        "description": "Query the local test results dataset with filters for status, test name, and limit.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "test_name": {
                    "type": "string",
                    "description": "Filter by test name (partial match)",
                },
                "status": {
                    "type": "string",
                    "enum": ["FAILED", "PASSED", "ALL"],
                    "default": "ALL",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results",
                    "default": 10,
                    "minimum": 1,
                    "maximum": 100,
                },
            },
            "required": [],
        },
    },
    {
        "name": "get_known_issues",
        "description": "Query the known engineering issues database filtered by component and severity.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "component": {
                    "type": "string",
                    "enum": ["bluetooth", "audio", "connection", "all"],
                    "default": "all",
                },
                "severity": {
                    "type": "string",
                    "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW", "ALL"],
                    "default": "ALL",
                },
            },
            "required": [],
        },
    },
]

# ---------------------------------------------------------------------------
# MCP JSON-RPC handler
# ---------------------------------------------------------------------------


def handle_tools_list() -> dict[str, Any]:
    """Return MCP tools/list response."""
    return {"tools": MCP_TOOLS}


def handle_tools_call(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Execute a tool call and return MCP-formatted response."""
    tool_map = {
        "read_test_report": read_test_report,
        "analyze_failures": analyze_failures,
        "search_documentation": search_documentation,
        "query_test_results": query_test_results,
        "get_known_issues": get_known_issues,
    }

    fn = tool_map.get(tool_name)
    if fn is None:
        return {
            "content": [{"type": "text", "text": f"Unknown tool: {tool_name}"}],
            "isError": True,
        }

    try:
        result = fn(arguments)
        return {
            "content": [{"type": "text", "text": json.dumps(result, indent=2)}],
            "isError": False,
        }
    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Tool error: {exc}"}],
            "isError": True,
        }


# ---------------------------------------------------------------------------
# Simple HTTP server (MCP over HTTP transport)
# ---------------------------------------------------------------------------


class MCPRequestHandler(BaseHTTPRequestHandler):
    """Minimal MCP HTTP handler for local development."""

    def log_message(self, fmt: str, *args) -> None:
        logger.debug("MCP: " + fmt, *args)

    def do_POST(self) -> None:
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length).decode("utf-8")

        try:
            request = json.loads(body)
            method = request.get("method", "")
            params = request.get("params", {})
            request_id = request.get("id", 1)

            if method == "tools/list":
                result = handle_tools_list()
            elif method == "tools/call":
                tool_name = params.get("name", "")
                arguments = params.get("arguments", {})
                result = handle_tools_call(tool_name, arguments)
            elif method == "initialize":
                result = {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "engineering-agent-mcp", "version": "1.0.0"},
                }
            else:
                result = {"error": f"Unknown method: {method}"}

            response = json.dumps({
                "jsonrpc": "2.0",
                "id": request_id,
                "result": result,
            })

        except Exception as exc:
            response = json.dumps({
                "jsonrpc": "2.0",
                "id": 1,
                "error": {"code": -32603, "message": str(exc)},
            })

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(response.encode("utf-8"))


def run_mcp_server(host: str = "localhost", port: int = 8001) -> None:
    """Start the MCP HTTP server."""
    server = HTTPServer((host, port), MCPRequestHandler)
    logger.info("MCP server running on http://%s:%d", host, port)
    logger.info("Available tools: %s", [t["name"] for t in MCP_TOOLS])
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("MCP server stopped")


# ---------------------------------------------------------------------------
# MCP client helper (for agent integration)
# ---------------------------------------------------------------------------


class MCPToolClient:
    """MCP client that calls the local MCP server."""

    def __init__(self, base_url: str = "http://localhost:8001") -> None:
        self.base_url = base_url

    def list_tools(self) -> list[dict[str, Any]]:
        """Get available tools from the MCP server."""
        import urllib.request
        payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
        req = urllib.request.Request(
            self.base_url,
            data=payload.encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read())
            return data.get("result", {}).get("tools", [])

    def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        """Call a tool on the MCP server."""
        import urllib.request
        payload = json.dumps({
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        })
        req = urllib.request.Request(
            self.base_url,
            data=payload.encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read())
            result = data.get("result", {})
            content = result.get("content", [{}])
            text = content[0].get("text", "") if content else ""
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return text


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO)
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8001
    run_mcp_server(port=port)
