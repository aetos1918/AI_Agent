"""
CLI entry point for the LLM-Powered Engineering Log Analyzer.

Usage:
    python -m log_analyzer.cli --file sample.log
    python -m log_analyzer.cli --file sample.log --llm gemini
    python -m log_analyzer.cli --file sample.log --llm mock --html report.html --json report.json
    python -m log_analyzer.cli --demo

Exit codes:
    0 = no critical events
    1 = critical events found (useful for CI/CD gates)
    2 = analysis error
"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .llm_analyzer import enrich_with_llm
from .offline_analyzer import analyze_file, analyze_text
from .reporter import format_terminal, save_html, save_json

logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


DEMO_LOG = """\
2024-01-15 10:23:41.112  E  bt_hci     : HCI ACL disconnect, reason=0x08 (connection timeout)
2024-01-15 10:23:41.890  E  bt_hci     : HCI ACL disconnect, reason=0x08 (connection timeout)
2024-01-15 10:23:42.231  W  bt_stack   : BT connection attempt failed after 3 retries
2024-01-15 10:23:43.001  E  bt_sco     : SCO setup rejected by remote device — eSCO params mismatch
2024-01-15 10:23:43.512  E  bt_sco     : SCO connection failed, air_mode incompatible
2024-01-15 10:23:44.001  E  audio_hal  : A2DP audio routing failure — sink not ready
2024-01-15 10:23:44.502  E  bt_hci     : HCI ACL disconnect, reason=0x22 (LMP response timeout)
2024-01-15 10:23:45.100  E  bt_hci     : HCI ACL disconnect, reason=0x22 (LMP response timeout)
2024-01-15 10:23:45.800  E  bt_hci     : HCI ACL disconnect, reason=0x22 (LMP response timeout)
2024-01-15 10:23:47.001  E  firmware   : PANIC: null pointer dereference in bt_reconnect_handler
2024-01-15 10:23:47.002  E  firmware   : COREDUMP: memory state captured at PC=0x08001234
2024-01-15 10:23:47.100  E  bt_stack   : BT ASSERT failed: conn_state == CONNECTED at bt_core.c:423
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="log_analyzer",
        description="LLM-Powered Engineering Log Analyzer — AI Engineering Masterclass P1",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  Offline analysis (no API key needed):
    python -m log_analyzer.cli --file bt_crash.log

  With LLM hypothesis generation (requires GOOGLE_API_KEY):
    python -m log_analyzer.cli --file bt_crash.log --llm gemini

  Mock LLM (offline demo):
    python -m log_analyzer.cli --file bt_crash.log --llm mock

  Demo with built-in synthetic log:
    python -m log_analyzer.cli --demo --llm mock

  Save reports:
    python -m log_analyzer.cli --file bt_crash.log --json out/report.json --html out/report.html

  Verbose mode:
    python -m log_analyzer.cli --file bt_crash.log --verbose
        """,
    )

    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--file", type=str, metavar="PATH",
                               help="Path to log file (.log or .txt)")
    source_group.add_argument("--text", type=str, metavar="TEXT",
                               help="Inline log text to analyze")
    source_group.add_argument("--demo", action="store_true",
                               help="Run analysis on built-in synthetic BT crash log")

    parser.add_argument("--llm", choices=["gemini", "groq", "mock"], default=None,
                        metavar="PROVIDER",
                        help="Enable LLM hypothesis generation: gemini, groq, or mock (offline)")
    parser.add_argument("--json", type=str, default=None, metavar="PATH",
                        help="Save JSON report to this path")
    parser.add_argument("--html", type=str, default=None, metavar="PATH",
                        help="Save HTML report to this path")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Enable verbose logging")
    parser.add_argument("--time-window", type=int, default=10, metavar="SECONDS",
                        help="Seconds between events to consider related (default: 10)")

    return parser


def main() -> int:
    """Main entry point. Returns exit code."""
    parser = build_parser()
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.INFO)

    # Load log content
    if args.demo:
        log_text = DEMO_LOG
        source_name = "demo_bt_crash.log"
        print("[DEMO] Running analysis on synthetic Bluetooth crash log...")
    elif args.file:
        p = Path(args.file)
        if not p.exists():
            print(f"ERROR: File not found: {args.file}", file=sys.stderr)
            return 2
        log_text = p.read_text(encoding="utf-8", errors="replace")
        source_name = p.name
        print(f"Loaded: {p.name}  ({len(log_text):,} chars)")
    else:
        log_text = args.text
        source_name = "inline_text"

    if not log_text or not log_text.strip():
        print("ERROR: Log content is empty.", file=sys.stderr)
        return 2

    # Stage 1: Offline rule-based analysis
    print(f"Analyzing (offline rule-based)...")
    try:
        summary = analyze_text(log_text, source_name=source_name,
                               time_window_seconds=args.time_window)
    except Exception as e:
        print(f"ERROR: Analysis failed: {e}", file=sys.stderr)
        return 2

    # Stage 2: Optional LLM enrichment
    if args.llm:
        print(f"Enriching with LLM ({args.llm})...")
        summary = enrich_with_llm(summary, provider=args.llm)

    # Print terminal report
    print(format_terminal(summary))

    # Save reports
    if args.json:
        saved = save_json(summary, args.json)
        print(f"JSON report saved: {saved}")

    if args.html:
        saved = save_html(summary, args.html)
        print(f"HTML report saved: {saved}")

    # Exit code 1 if critical events found (CI/CD gate)
    return 1 if summary.has_critical else 0


def entry_point() -> None:
    """Console script entry point."""
    sys.exit(main())


if __name__ == "__main__":
    sys.exit(main())
