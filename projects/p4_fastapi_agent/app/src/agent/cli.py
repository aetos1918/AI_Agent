"""
CLI interface for the AI Engineering Agent.

Usage:
    python -m agent.cli --task "Analyze BT disconnect failures"
    python -m agent.cli --demo
    python -m agent.cli --task "What caused reconnect failures?" --provider gemini
    python -m agent.cli --task "Show known issues" --trace
"""

from __future__ import annotations

import argparse
import json
import logging
import sys

from agent.workflow import EngineeringAgent

logger = logging.getLogger(__name__)

DEMO_TASKS = [
    "Analyze the latest BT disconnect test report and identify root causes",
    "What are the known BT issues affecting firmware 2.3.1?",
    "Search documentation for BT reconnection timeout specifications",
    "Query failed test results for bt_reconnect tests",
]


def _setup_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.WARNING
    logging.basicConfig(
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        level=level,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m agent.cli",
        description="AI Engineering Agent — Analyze automation test failures",
    )
    parser.add_argument("--task", "-t", help="Investigation task to perform")
    parser.add_argument("--demo", action="store_true", help="Run demo with sample tasks")
    parser.add_argument(
        "--provider",
        default="mock",
        choices=["mock", "gemini", "groq"],
        help="LLM provider (default: mock — offline)",
    )
    parser.add_argument("--max-iterations", type=int, default=10)
    parser.add_argument("--trace", action="store_true", help="Show full execution trace")
    parser.add_argument("--json-output", action="store_true", help="Output as JSON")
    parser.add_argument("--verbose", "-v", action="store_true")

    args = parser.parse_args(argv)
    _setup_logging(args.verbose)

    agent = EngineeringAgent(
        llm_provider=args.provider,
        max_iterations=args.max_iterations,
    )

    if args.demo:
        print("\n=== AI Engineering Agent — Offline Demo ===\n")
        print("Running 2 demo tasks with MOCK provider...\n")
        for task in DEMO_TASKS[:2]:
            print(f"Task: {task}")
            print("-" * 50)
            response = agent.run(task)
            print(response.display())
            if args.trace:
                print("\nTrace:")
                print(response.trace_summary)
            print()
        return 0

    if not args.task:
        parser.print_help()
        return 1

    print(f"\nTask: {args.task}")
    print("Running agent...\n")

    response = agent.run(args.task)

    if args.json_output:
        print(json.dumps({
            "task": response.task,
            "answer": response.answer,
            "status": response.status.value,
            "iterations": response.iterations_used,
            "tools_called": response.tools_called,
            "time_ms": response.total_time_ms,
        }, indent=2))
    else:
        print(response.display())
        if args.trace:
            print("\nExecution Trace:")
            print(response.trace_summary)

    return 0 if response.status.value == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
