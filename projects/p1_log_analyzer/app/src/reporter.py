"""
Report generators - JSON, HTML, and terminal output.

Separates presentation from analysis logic.
Each format clearly labels what is observed vs hypothesized.
"""
from __future__ import annotations

import json
from pathlib import Path

from .models import IncidentSummary, Severity


# Severity color map
_SEVERITY_COLORS = {
    "CRITICAL": "#f85149",
    "HIGH": "#ffa657",
    "MEDIUM": "#e3b341",
    "LOW": "#3fb950",
    "INFO": "#58a6ff",
}

# HTML/CSS template (kept as plain string to avoid f-string brace conflicts)
_HTML_CSS = """
  :root {
    --bg: #0d1117; --surface: #161b22; --border: #30363d;
    --text: #e6edf3; --muted: #8b949e; --accent: #58a6ff;
    --purple: #d2a8ff; --green: #3fb950; --red: #f85149;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: var(--bg); color: var(--text);
         font-family: system-ui, -apple-system, sans-serif;
         padding: 32px; max-width: 1100px; margin: 0 auto; line-height: 1.6; }
  h1 { font-size: 28px; margin-bottom: 4px;
       background: linear-gradient(90deg, #58a6ff, #d2a8ff);
       -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
  h2 { font-size: 18px; color: var(--accent); border-bottom: 1px solid var(--border);
        padding-bottom: 8px; margin: 32px 0 16px; }
  h3 { font-size: 15px; color: var(--purple); margin: 20px 0 10px; }
  .meta { color: var(--muted); font-size: 13px; margin-bottom: 24px; }
  .stats { display: flex; flex-wrap: wrap; gap: 12px; margin: 20px 0; }
  .stat { background: var(--surface); border: 1px solid var(--border);
           border-radius: 8px; padding: 14px 20px; min-width: 120px; text-align: center; }
  .stat-num { font-size: 32px; font-weight: 900; color: var(--accent); }
  .stat-label { font-size: 11px; color: var(--muted); text-transform: uppercase; }
  .card { background: var(--surface); border: 1px solid var(--border);
           border-left: 4px solid var(--accent); border-radius: 6px; padding: 16px; margin: 10px 0; }
  .card-header { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 4px;
            font-size: 11px; font-weight: 700; color: #000; }
  table { width: 100%; border-collapse: collapse; font-size: 13px; margin: 10px 0; }
  th { background: var(--surface); color: var(--muted); text-transform: uppercase;
        font-size: 11px; padding: 10px 12px; border-bottom: 1px solid var(--border); text-align: left; }
  td { padding: 9px 12px; border-bottom: 1px solid #21262d; vertical-align: top; }
  tr:hover td { background: #1c2128; }
  .disclaimer { background: #1c1a0f; border: 1px solid #bb8009; border-radius: 8px;
                 padding: 16px; margin: 16px 0; font-size: 13px; color: #e3b341; }
  ul, ol { padding-left: 20px; }
  li { margin: 6px 0; }
  .muted { color: var(--muted); font-size: 13px; }
  .summary-box { background: var(--surface); border: 1px solid var(--border);
                  border-radius: 8px; padding: 20px; margin: 16px 0; font-size: 14px; }
  .mode-badge { display: inline-block; padding: 3px 10px; border-radius: 12px;
                 background: #1f2937; border: 1px solid var(--border);
                 font-size: 12px; color: var(--muted); }
"""


# ══════════════════════════════════════════════════════════════════
# TERMINAL REPORT
# ══════════════════════════════════════════════════════════════════

def format_terminal(summary: IncidentSummary) -> str:
    """Format IncidentSummary as a human-readable terminal report."""
    SEP = "=" * 68
    lines = [
        "",
        SEP,
        "  LLM-POWERED ENGINEERING LOG ANALYZER",
        f"  Report ID : {summary.report_id}",
        f"  Source    : {summary.source_file}",
        f"  Mode      : {summary.analysis_mode}",
        f"  Generated : {summary.generated_at.strftime('%Y-%m-%d %H:%M:%S')}",
        SEP,
        "",
        "-- STATISTICS --------------------------------------------------",
        f"  Lines Parsed : {summary.total_lines_parsed:,}",
        f"  Events Found : {summary.total_events_found}",
        f"  CRITICAL     : {summary.critical_count}",
        f"  HIGH         : {summary.high_count}",
        f"  MEDIUM       : {summary.medium_count}",
        f"  LOW          : {summary.low_count}",
        "",
        "-- RULE-BASED SUMMARY (Factual - Directly Observed) -----------",
        f"  {summary.rule_based_summary}",
    ]

    if summary.top_failure_patterns:
        lines += ["", "-- TOP FAILURE PATTERNS ----------------------------------------"]
        for pat in summary.top_failure_patterns:
            lines.append(f"  * {pat}")

    if summary.events:
        lines += ["", f"-- EVENTS ({len(summary.events)}) -------------------------------------------"]
        icons = {
            Severity.CRITICAL: "[CRIT]",
            Severity.HIGH: "[HIGH]",
            Severity.MEDIUM: "[MED] ",
            Severity.LOW: "[LOW] ",
            Severity.INFO: "[INFO]",
        }
        for evt in summary.events[:30]:
            icon = icons.get(evt.severity, "[    ]")
            lines.append(
                f"  {icon} L{evt.line_number:>5}  {evt.event_type.value:<20}  {evt.description[:60]}"
            )
        if len(summary.events) > 30:
            lines.append(f"  ... and {len(summary.events) - 30} more events (see JSON/HTML report)")

    if summary.groups:
        lines += ["", f"-- FAILURE GROUPS ({len(summary.groups)}) -------------------------------------"]
        for grp in summary.groups:
            lines += [
                "",
                f"  [{grp.severity.value}] {grp.group_name}",
                f"    Events: {grp.event_count}  |  Type: {grp.primary_event_type.value}",
                f"    Cause:  {grp.suspected_cause[:100]}",
            ]

    lines += ["", "-- IMMEDIATE ACTIONS (Rule-Based Recommendations) ---------------"]
    for i, action in enumerate(summary.immediate_actions, 1):
        lines += ["", f"  {i}. {action}"]

    if summary.llm_analysis:
        la = summary.llm_analysis
        lines += [
            "",
            f"-- LLM HYPOTHESIS (Provider: {la.provider} | Model: {la.model}) -----",
            f"  {la.hypothesis_disclaimer}",
            "",
            "  PRIMARY HYPOTHESIS:",
            f"  {la.primary_hypothesis}",
        ]
        if la.alternative_hypotheses:
            lines.append("")
            lines.append("  ALTERNATIVE HYPOTHESES:")
            for h in la.alternative_hypotheses:
                lines.append(f"    * {h}")
        if la.investigation_steps:
            lines.append("")
            lines.append("  INVESTIGATION STEPS (to validate/refute hypothesis):")
            for i, step in enumerate(la.investigation_steps, 1):
                lines.append(f"    {i}. {step}")

    lines += ["", SEP, ""]
    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════
# JSON REPORT
# ══════════════════════════════════════════════════════════════════

def save_json(summary: IncidentSummary, output_path: "str | Path") -> Path:
    """Save IncidentSummary as a structured JSON report."""
    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    data = summary.model_dump(mode="json")
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return p


# ══════════════════════════════════════════════════════════════════
# HTML HELPERS
# ══════════════════════════════════════════════════════════════════

def _events_table(summary: IncidentSummary) -> str:
    if not summary.events:
        return '<p class="muted">No failure events detected.</p>'
    rows = []
    for evt in summary.events:
        color = _SEVERITY_COLORS.get(evt.severity.value, "#8b949e")
        badge = f'<span class="badge" style="background:{color}">{evt.severity.value}</span>'
        rows.append(
            "<tr>"
            f"<td>{badge}</td>"
            f"<td>{evt.event_type.value}</td>"
            f'<td style="font-family:monospace;font-size:11px">{evt.component}</td>'
            f"<td>{evt.line_number}</td>"
            f'<td style="font-size:12px">{evt.description[:80]}</td>'
            "</tr>"
        )
    header = (
        "<table><thead><tr>"
        "<th>Severity</th><th>Type</th><th>Component</th><th>Line</th><th>Description</th>"
        "</tr></thead><tbody>"
    )
    return header + "".join(rows) + "</tbody></table>"


def _groups_cards(summary: IncidentSummary) -> str:
    if not summary.groups:
        return '<p class="muted">No failure groups formed.</p>'
    parts = []
    for grp in summary.groups:
        color = _SEVERITY_COLORS.get(grp.severity.value, "#8b949e")
        badge = f'<span class="badge" style="background:{color}">{grp.severity.value}</span>'
        parts.append(
            f'<div class="card" style="border-left-color:{color}">'
            f'<div class="card-header">{badge} <strong>{grp.group_name}</strong></div>'
            f"<p><strong>Events:</strong> {grp.event_count} &nbsp;|&nbsp; "
            f"<strong>Type:</strong> {grp.primary_event_type.value}</p>"
            f"<p><strong>Rule-Based Inference:</strong> {grp.suspected_cause}</p>"
            "</div>"
        )
    return "\n".join(parts)


def _llm_section(summary: IncidentSummary) -> str:
    if not summary.llm_analysis:
        return (
            '<div class="card" style="border-left-color:#58a6ff">'
            '<p class="muted">No LLM analysis — run with --llm gemini or --llm groq to enable.</p>'
            "</div>"
        )
    la = summary.llm_analysis
    alt_items = "".join(f"<li>{h}</li>" for h in la.alternative_hypotheses)
    step_items = "".join(f"<li>{s}</li>" for s in la.investigation_steps)
    return (
        '<div class="disclaimer">'
        "Warning: <strong>LLM HYPOTHESIS DISCLAIMER</strong><br>"
        f"{la.hypothesis_disclaimer}<br>"
        f'<span class="muted">Provider: {la.provider} | Model: {la.model}</span>'
        "</div>"
        "<h3>Primary Hypothesis</h3>"
        '<div class="card" style="border-left-color:#d2a8ff">'
        f"<p>{la.primary_hypothesis}</p></div>"
        "<h3>Alternative Hypotheses</h3>"
        f"<ul>{alt_items}</ul>"
        "<h3>Investigation Steps (to validate hypothesis)</h3>"
        f"<ol>{step_items}</ol>"
    )


# ══════════════════════════════════════════════════════════════════
# HTML REPORT
# ══════════════════════════════════════════════════════════════════

def save_html(summary: IncidentSummary, output_path: "str | Path") -> Path:
    """Save IncidentSummary as a styled HTML report."""
    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)

    actions_html = "".join(f"<li>{a}</li>" for a in summary.immediate_actions)
    patterns_html = "".join(f"<li>{pat}</li>" for pat in summary.top_failure_patterns)
    if not patterns_html:
        patterns_html = '<li class="muted">No patterns detected</li>'

    crit_color = "#f85149" if summary.critical_count > 0 else "#3fb950"
    ts = summary.generated_at.strftime("%Y-%m-%d %H:%M:%S")

    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">',
        f"<title>Log Analysis Report - {summary.report_id}</title>",
        f"<style>{_HTML_CSS}</style>",
        "</head>",
        "<body>",
        "<h1>Engineering Log Analysis Report</h1>",
        '<p class="meta">',
        f"  Report: <strong>{summary.report_id}</strong> &nbsp;|&nbsp;",
        f"  Source: <strong>{summary.source_file}</strong> &nbsp;|&nbsp;",
        f'  Mode: <span class="mode-badge">{summary.analysis_mode}</span> &nbsp;|&nbsp;',
        f"  Generated: {ts}",
        "</p>",
        '<div class="stats">',
        f'  <div class="stat"><div class="stat-num">{summary.total_lines_parsed:,}</div>'
        f'<div class="stat-label">Lines Parsed</div></div>',
        f'  <div class="stat"><div class="stat-num">{summary.total_events_found}</div>'
        f'<div class="stat-label">Events Found</div></div>',
        f'  <div class="stat"><div class="stat-num" style="color:{crit_color}">'
        f'{summary.critical_count}</div><div class="stat-label">Critical</div></div>',
        f'  <div class="stat"><div class="stat-num" style="color:#ffa657">'
        f'{summary.high_count}</div><div class="stat-label">High</div></div>',
        f'  <div class="stat"><div class="stat-num" style="color:#e3b341">'
        f'{summary.medium_count}</div><div class="stat-label">Medium</div></div>',
        "</div>",
        '<h2>Rule-Based Summary <span style="font-size:12px;color:#8b949e;font-weight:normal">'
        "(Factual - Directly Observed)</span></h2>",
        f'<div class="summary-box">{summary.rule_based_summary}</div>',
        "<h2>Top Failure Patterns</h2>",
        f"<ul>{patterns_html}</ul>",
        f"<h2>Failure Events ({len(summary.events)})</h2>",
        _events_table(summary),
        f"<h2>Failure Groups ({len(summary.groups)})</h2>",
        _groups_cards(summary),
        '<h2>Immediate Actions <span style="font-size:12px;color:#8b949e;font-weight:normal">'
        "(Rule-Based Recommendations)</span></h2>",
        f"<ol>{actions_html}</ol>",
        '<h2>LLM Analysis <span style="font-size:12px;color:#e3b341;font-weight:normal">'
        "Warning - Hypotheses Only - Requires Engineer Validation</span></h2>",
        _llm_section(summary),
        '<hr style="border-color: #30363d; margin: 40px 0 20px;">',
        '<p class="muted" style="font-size:12px">',
        "  Generated by LLM-Powered Engineering Log Analyzer - AI Engineering Masterclass Project P1<br>",
        "  Rule-based findings are factual. LLM findings are hypotheses requiring validation.",
        "</p>",
        "</body>",
        "</html>",
    ]

    p.write_text("\n".join(parts), encoding="utf-8")
    return p
