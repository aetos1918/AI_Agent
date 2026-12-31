"""
Portfolio Project 1: LLM-Powered Test Log Analyzer
===================================================
Analyzes test logs and crash dumps using LLMs to generate
structured failure reports with root cause analysis and fix suggestions.

Usage:
    python log_analyzer.py --file path/to/error.log
    python log_analyzer.py --file path/to/error.log --provider groq
    python log_analyzer.py --text "ERROR: NullPointerException at line 42"

Requirements:
    - GOOGLE_API_KEY or GROQ_API_KEY in .env
    - uv add langchain langchain-google-genai langchain-groq pydantic python-dotenv rich

Author: AI Engineering Masterclass — Portfolio Project 1
"""
import os
import sys
import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.language_models import BaseChatModel
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()


# ══════════════════════════════════════════════════════════════════
# DATA MODELS (Pydantic v2)
# ══════════════════════════════════════════════════════════════════

class ErrorEntry(BaseModel):
    """A single error/failure extracted from the log."""
    error_type: str = Field(description="Type/class of error (e.g., AssertionError, NullPointerException)")
    severity: str = Field(description="CRITICAL, HIGH, MEDIUM, or LOW")
    component: str = Field(description="Component or module where error occurred")
    line_number: Optional[str] = Field(default=None, description="Line number if available")
    error_message: str = Field(description="The actual error message text")
    stack_trace_summary: Optional[str] = Field(default=None, description="Brief summary of stack trace")


class FailureReport(BaseModel):
    """Complete structured failure analysis report."""
    summary: str = Field(description="1-2 sentence executive summary of the failures")
    total_errors: int = Field(description="Total number of errors found")
    critical_errors: int = Field(description="Number of CRITICAL severity errors")
    errors: list[ErrorEntry] = Field(description="List of all errors found")
    root_cause: str = Field(description="Most likely root cause of the primary failure")
    suggested_fixes: list[str] = Field(description="Prioritized list of suggested fixes, most important first")
    affected_components: list[str] = Field(description="List of components affected by failures")
    next_investigation_steps: list[str] = Field(description="Concrete next steps for the engineer")


# ══════════════════════════════════════════════════════════════════
# LLM PROVIDER FACTORY
# ══════════════════════════════════════════════════════════════════

def get_llm(provider: str = "gemini", temperature: float = 0.0) -> BaseChatModel:
    """
    Return a configured LLM for the specified provider.
    
    Uses temperature=0.0 by default for consistent, deterministic analysis.
    Structured output extraction benefits from deterministic generation.
    """
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not found in .env")
        return ChatGoogleGenerativeAI(
            model="gemini-1.5-flash",
            google_api_key=api_key,
            temperature=temperature,
            max_tokens=2048,
        )
    elif provider == "groq":
        from langchain_groq import ChatGroq
        api_key = os.getenv("GROQ_API_KEY")
        if not api_key:
            raise ValueError("GROQ_API_KEY not found in .env")
        return ChatGroq(
            model="llama-3.1-8b-instant",
            groq_api_key=api_key,
            temperature=temperature,
            max_tokens=2048,
        )
    else:
        raise ValueError(f"Unsupported provider: {provider}")


# ══════════════════════════════════════════════════════════════════
# LOG CHUNKING (handle large log files)
# ══════════════════════════════════════════════════════════════════

def chunk_log(log_text: str, max_chars: int = 8000) -> list[str]:
    """
    Split large log files into chunks for LLM processing.
    
    Strategy: Prioritize recent entries (bottom of log) and error lines.
    Most test logs have the most relevant failures near the end.
    
    Args:
        log_text: Full log file content
        max_chars: Max characters per chunk (~2000 tokens at 4 chars/token)
    
    Returns:
        List of log chunks to analyze
    """
    if len(log_text) <= max_chars:
        return [log_text]
    
    lines = log_text.split('\n')
    
    # Priority 1: Lines containing error indicators
    error_lines = [
        line for line in lines
        if any(keyword in line.upper() for keyword in
               ['ERROR', 'FAIL', 'EXCEPTION', 'CRITICAL', 'ASSERT', 'TRACEBACK'])
    ]
    
    # Priority 2: Last N lines (most recent log entries)
    last_lines = lines[-100:]  # Last 100 lines
    
    # Combine and deduplicate
    priority_content = '\n'.join(dict.fromkeys(error_lines + last_lines))
    
    if len(priority_content) <= max_chars:
        return [priority_content]
    
    # If still too large, return just the last portion
    return [priority_content[-max_chars:]]


# ══════════════════════════════════════════════════════════════════
# SYSTEM PROMPT
# ══════════════════════════════════════════════════════════════════

ANALYSIS_SYSTEM_PROMPT = """You are an expert software quality engineer and log analyst.
Your task is to analyze test logs, error outputs, and crash dumps, then produce a 
structured JSON failure report.

Analysis guidelines:
1. Identify ALL errors, failures, and exceptions in the log
2. Classify severity: CRITICAL (system crash/data loss), HIGH (feature broken), 
   MEDIUM (degraded functionality), LOW (warnings/minor issues)
3. Identify the ROOT CAUSE — the underlying reason, not just the symptom
4. Suggest CONCRETE, actionable fixes — not generic advice
5. Consider common patterns: null pointer exceptions, timing issues, 
   resource exhaustion, configuration errors, test environment issues
6. For Python logs: pay attention to Traceback blocks and assertion failures
7. For test logs: distinguish between test framework errors vs application errors

CRITICAL INSTRUCTION: You MUST respond with ONLY valid JSON matching the schema below.
Do NOT include any text before or after the JSON.
Do NOT use markdown code blocks.
Just the raw JSON object.

Required JSON schema:
{
  "summary": "string — 1-2 sentence executive summary",
  "total_errors": integer,
  "critical_errors": integer,
  "errors": [
    {
      "error_type": "string",
      "severity": "CRITICAL|HIGH|MEDIUM|LOW",
      "component": "string",
      "line_number": "string or null",
      "error_message": "string",
      "stack_trace_summary": "string or null"
    }
  ],
  "root_cause": "string — specific root cause explanation",
  "suggested_fixes": ["string array — prioritized fixes"],
  "affected_components": ["string array"],
  "next_investigation_steps": ["string array — concrete next steps"]
}"""


# ══════════════════════════════════════════════════════════════════
# CORE ANALYSIS ENGINE
# ══════════════════════════════════════════════════════════════════

class LogAnalyzer:
    """
    LLM-powered log analysis engine.
    
    Key design decisions:
    - temperature=0 for deterministic, consistent analysis
    - JSON output parsing with Pydantic validation
    - Fallback to raw text analysis if JSON parsing fails
    - Chunking strategy for large log files
    """
    
    def __init__(self, provider: str = "gemini"):
        self.llm = get_llm(provider, temperature=0.0)
        self.provider = provider
    
    def analyze(self, log_text: str) -> FailureReport:
        """
        Analyze log text and return a structured FailureReport.
        
        Args:
            log_text: Raw log content (file content or pasted text)
        
        Returns:
            FailureReport Pydantic model with all analysis fields
        
        Raises:
            ValueError: If LLM returns invalid JSON after retries
        """
        # Handle large log files by chunking
        chunks = chunk_log(log_text)
        
        if len(chunks) == 1:
            return self._analyze_chunk(chunks[0])
        else:
            # For multi-chunk logs, analyze each chunk and merge
            return self._analyze_multi_chunk(chunks)
    
    def _analyze_chunk(self, log_chunk: str) -> FailureReport:
        """Analyze a single log chunk."""
        messages = [
            SystemMessage(content=ANALYSIS_SYSTEM_PROMPT),
            HumanMessage(content=f"Analyze this log and return JSON only:\n\n{log_chunk}"),
        ]
        
        # Retry up to 3 times for valid JSON
        for attempt in range(3):
            try:
                response = self.llm.invoke(messages)
                raw = response.content.strip()
                
                # Clean up common LLM JSON formatting issues
                raw = self._clean_json_response(raw)
                
                data = json.loads(raw)
                return FailureReport(**data)
                
            except json.JSONDecodeError as e:
                if attempt == 2:
                    # Last resort: return a minimal report
                    return self._create_fallback_report(log_chunk, str(e))
                # Retry with explicit reminder
                messages.append(
                    HumanMessage(content="Your response was not valid JSON. Return ONLY the JSON object, nothing else.")
                )
            except Exception as e:
                if attempt == 2:
                    raise ValueError(f"Analysis failed after 3 attempts: {e}")
        
        raise ValueError("Analysis failed: could not obtain valid JSON response")
    
    def _analyze_multi_chunk(self, chunks: list[str]) -> FailureReport:
        """Analyze multiple chunks and merge results."""
        # Analyze the most important chunk (usually last = most recent)
        primary_report = self._analyze_chunk(chunks[-1])
        
        # Note: for a production system, you would merge reports from all chunks
        # and deduplicate errors. For this portfolio project, we analyze the
        # most relevant chunk (errors + recent entries).
        
        primary_report.summary = (
            f"[Large log analyzed — showing most recent/relevant section] "
            + primary_report.summary
        )
        return primary_report
    
    def _clean_json_response(self, raw: str) -> str:
        """Clean common LLM JSON formatting issues."""
        # Remove markdown code fences if present
        if raw.startswith("```json"):
            raw = raw[7:]
        elif raw.startswith("```"):
            raw = raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]
        
        # Find the JSON object boundaries
        start = raw.find('{')
        end = raw.rfind('}') + 1
        if start >= 0 and end > start:
            raw = raw[start:end]
        
        return raw.strip()
    
    def _create_fallback_report(self, log_text: str, error: str) -> FailureReport:
        """Create a minimal report when JSON parsing fails completely."""
        # Count error lines as a fallback
        error_lines = [
            line for line in log_text.split('\n')
            if any(kw in line.upper() for kw in ['ERROR', 'FAIL', 'EXCEPTION'])
        ]
        
        return FailureReport(
            summary=f"Log analysis completed with parsing issues. Found {len(error_lines)} error lines.",
            total_errors=len(error_lines),
            critical_errors=0,
            errors=[],
            root_cause="Unable to determine — LLM returned non-parseable response. Manual review required.",
            suggested_fixes=["Review log manually", "Check for unstructured error formats"],
            affected_components=["Unknown — parsing failed"],
            next_investigation_steps=[
                "Review raw log manually",
                f"JSON parse error: {error[:200]}",
            ]
        )


# ══════════════════════════════════════════════════════════════════
# REPORT FORMATTING
# ══════════════════════════════════════════════════════════════════

def format_report_terminal(report: FailureReport, source: str = "") -> str:
    """Format FailureReport for terminal display using rich styling."""
    lines = []
    
    sep = "═" * 65
    lines.append(f"\n{sep}")
    lines.append("  LLM-POWERED LOG ANALYSIS REPORT")
    if source:
        lines.append(f"  Source: {source}")
    lines.append(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(sep)
    
    # Summary
    lines.append(f"\n📋 SUMMARY\n{'-'*40}")
    lines.append(f"  {report.summary}")
    lines.append(f"\n  Total Errors:    {report.total_errors}")
    lines.append(f"  Critical Errors: {report.critical_errors}")
    
    # Errors
    if report.errors:
        lines.append(f"\n🚨 ERRORS FOUND ({len(report.errors)})\n{'-'*40}")
        for i, error in enumerate(report.errors, 1):
            severity_icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢"}.get(error.severity, "⚪")
            lines.append(f"\n  {severity_icon} [{error.severity}] Error {i}: {error.error_type}")
            lines.append(f"     Component:  {error.component}")
            if error.line_number:
                lines.append(f"     Line:       {error.line_number}")
            lines.append(f"     Message:    {error.error_message[:120]}")
            if error.stack_trace_summary:
                lines.append(f"     Traceback:  {error.stack_trace_summary[:100]}")
    
    # Root Cause
    lines.append(f"\n🔍 ROOT CAUSE\n{'-'*40}")
    lines.append(f"  {report.root_cause}")
    
    # Suggested Fixes
    lines.append(f"\n🔧 SUGGESTED FIXES\n{'-'*40}")
    for i, fix in enumerate(report.suggested_fixes, 1):
        lines.append(f"  {i}. {fix}")
    
    # Affected Components
    if report.affected_components:
        lines.append(f"\n📦 AFFECTED COMPONENTS\n{'-'*40}")
        for comp in report.affected_components:
            lines.append(f"  • {comp}")
    
    # Next Steps
    if report.next_investigation_steps:
        lines.append(f"\n👉 NEXT INVESTIGATION STEPS\n{'-'*40}")
        for i, step in enumerate(report.next_investigation_steps, 1):
            lines.append(f"  {i}. {step}")
    
    lines.append(f"\n{sep}\n")
    return '\n'.join(lines)


def save_report_json(report: FailureReport, output_path: str) -> None:
    """Save the report as a JSON file."""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(report.model_dump(), f, indent=2, ensure_ascii=False)
    print(f"✅ JSON report saved to: {output_path}")


def save_report_html(report: FailureReport, output_path: str, source: str = "") -> None:
    """Save the report as a simple HTML file."""
    severity_colors = {
        "CRITICAL": "#f85149",
        "HIGH": "#ffa657",
        "MEDIUM": "#e3b341",
        "LOW": "#3fb950"
    }
    
    errors_html = ""
    for error in report.errors:
        color = severity_colors.get(error.severity, "#8b949e")
        errors_html += f"""
        <div style="background:#161b22;border:1px solid #30363d;border-left:4px solid {color};
                    border-radius:6px;padding:14px;margin:10px 0">
          <div style="display:flex;justify-content:space-between;margin-bottom:8px">
            <strong style="color:{color}">{error.severity}: {error.error_type}</strong>
            <span style="color:#8b949e;font-size:12px">{error.component}</span>
          </div>
          <div style="font-family:monospace;font-size:12px;color:#a5d6ff">{error.error_message}</div>
          {f'<div style="color:#8b949e;font-size:11px;margin-top:6px">{error.stack_trace_summary}</div>' if error.stack_trace_summary else ''}
        </div>"""
    
    fixes_html = '\n'.join(
        f'<li style="margin:6px 0;color:#e6edf3">{fix}</li>'
        for fix in report.suggested_fixes
    )
    
    steps_html = '\n'.join(
        f'<li style="margin:6px 0;color:#e6edf3">{step}</li>'
        for step in report.next_investigation_steps
    )
    
    html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8">
<title>Log Analysis Report</title>
<style>body{{background:#0d1117;color:#e6edf3;font-family:system-ui,sans-serif;padding:32px;max-width:900px;margin:0 auto}}
h1{{background:linear-gradient(90deg,#58a6ff,#d2a8ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
h2{{color:#58a6ff;border-bottom:1px solid #30363d;padding-bottom:8px}}
.stat{{display:inline-block;background:#161b22;border:1px solid #30363d;border-radius:8px;padding:12px 20px;margin:5px}}
.stat-num{{font-size:28px;font-weight:900;color:#58a6ff}}
.stat-label{{font-size:11px;color:#8b949e;text-transform:uppercase}}
</style></head>
<body>
<h1>🔬 Log Analysis Report</h1>
<p style="color:#8b949e">Source: {source} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
<p style="font-size:16px">{report.summary}</p>
<div>
  <div class="stat"><div class="stat-num">{report.total_errors}</div><div class="stat-label">Total Errors</div></div>
  <div class="stat"><div class="stat-num" style="color:#f85149">{report.critical_errors}</div><div class="stat-label">Critical</div></div>
  <div class="stat"><div class="stat-num" style="color:#3fb950">{len(report.suggested_fixes)}</div><div class="stat-label">Fixes Suggested</div></div>
</div>
<h2>🚨 Errors Found</h2>
{errors_html if errors_html else '<p style="color:#8b949e">No structured errors extracted.</p>'}
<h2>🔍 Root Cause</h2>
<p style="background:#161b22;border:1px solid #30363d;border-radius:6px;padding:14px">{report.root_cause}</p>
<h2>🔧 Suggested Fixes</h2>
<ol style="padding-left:20px">{fixes_html}</ol>
<h2>👉 Next Investigation Steps</h2>
<ol style="padding-left:20px">{steps_html}</ol>
</body></html>"""
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"✅ HTML report saved to: {output_path}")


# ══════════════════════════════════════════════════════════════════
# CLI ENTRY POINT
# ══════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="LLM-Powered Log Analyzer — Portfolio Project 1",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python log_analyzer.py --file error.log
  python log_analyzer.py --file crash.log --provider groq
  python log_analyzer.py --text "ERROR: Connection timeout at line 42"
  python log_analyzer.py --file test.log --output-json report.json --output-html report.html
        """
    )
    
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--file", type=str, help="Path to log file to analyze")
    input_group.add_argument("--text", type=str, help="Log text to analyze directly")
    
    parser.add_argument("--provider", choices=["gemini", "groq"], default="gemini",
                        help="LLM provider (default: gemini)")
    parser.add_argument("--output-json", type=str, default=None,
                        help="Save JSON report to this path")
    parser.add_argument("--output-html", type=str, default=None,
                        help="Save HTML report to this path")
    
    args = parser.parse_args()
    
    # Load log content
    if args.file:
        log_path = Path(args.file)
        if not log_path.exists():
            print(f"❌ Error: File not found: {args.file}", file=sys.stderr)
            sys.exit(1)
        log_text = log_path.read_text(encoding='utf-8', errors='replace')
        source = str(log_path.name)
        print(f"📂 Loaded: {log_path.name} ({len(log_text):,} chars, ~{len(log_text)//4:,} tokens)")
    else:
        log_text = args.text
        source = "Direct input"
    
    if not log_text.strip():
        print("❌ Error: Log content is empty", file=sys.stderr)
        sys.exit(1)
    
    # Run analysis
    print(f"🤖 Analyzing with {args.provider.upper()}...")
    
    try:
        analyzer = LogAnalyzer(provider=args.provider)
        report = analyzer.analyze(log_text)
    except ValueError as e:
        print(f"❌ Analysis failed: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Display terminal report
    print(format_report_terminal(report, source=source))
    
    # Save reports if requested
    if args.output_json:
        save_report_json(report, args.output_json)
    
    if args.output_html:
        save_report_html(report, args.output_html, source=source)
    
    # Exit code: 1 if critical errors found (useful for CI/CD pipelines)
    sys.exit(1 if report.critical_errors > 0 else 0)


if __name__ == "__main__":
    main()
