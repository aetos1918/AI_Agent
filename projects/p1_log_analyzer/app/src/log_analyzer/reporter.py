"""
Report generators - JSON, HTML, and terminal output.
"""
from __future__ import annotations

import json
from pathlib import Path

from .models import IncidentSummary, Severity

_SEV_COLORS = {
    "CRITICAL": "#f85149", "HIGH": "#ffa657",
    "MEDIUM": "#e3b341", "LOW": "#3fb950", "INFO": "#58a6ff",
}

_CSS = """
  :root { --bg:#0d1117;--sur:#161b22;--brd:#30363d;--txt:#e6edf3;--mut:#8b949e;--acc:#58a6ff; }
  *{box-sizing:border-box;margin:0;padding:0;}
  body{background:var(--bg);color:var(--txt);font-family:system-ui,sans-serif;padding:32px;max-width:1100px;margin:0 auto;line-height:1.6;}
  h1{font-size:28px;background:linear-gradient(90deg,#58a6ff,#d2a8ff);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
  h2{font-size:18px;color:var(--acc);border-bottom:1px solid var(--brd);padding-bottom:8px;margin:32px 0 16px;}
  h3{font-size:15px;color:#d2a8ff;margin:20px 0 10px;}
  .meta{color:var(--mut);font-size:13px;margin-bottom:24px;}
  .stats{display:flex;flex-wrap:wrap;gap:12px;margin:20px 0;}
  .stat{background:var(--sur);border:1px solid var(--brd);border-radius:8px;padding:14px 20px;min-width:120px;text-align:center;}
  .stat-num{font-size:32px;font-weight:900;color:var(--acc);}
  .stat-label{font-size:11px;color:var(--mut);text-transform:uppercase;}
  .card{background:var(--sur);border:1px solid var(--brd);border-left:4px solid var(--acc);border-radius:6px;padding:16px;margin:10px 0;}
  .badge{display:inline-block;padding:2px 8px;border-radius:4px;font-size:11px;font-weight:700;color:#000;}
  table{width:100%;border-collapse:collapse;font-size:13px;}
  th{background:var(--sur);color:var(--mut);text-transform:uppercase;font-size:11px;padding:10px 12px;border-bottom:1px solid var(--brd);text-align:left;}
  td{padding:9px 12px;border-bottom:1px solid #21262d;}
  .disc{background:#1c1a0f;border:1px solid #bb8009;border-radius:8px;padding:16px;margin:16px 0;color:#e3b341;}
  ul,ol{padding-left:20px;} li{margin:6px 0;}
  .muted{color:var(--mut);font-size:13px;}
  .sbox{background:var(--sur);border:1px solid var(--brd);border-radius:8px;padding:20px;margin:16px 0;}
"""


def format_terminal(summary: IncidentSummary) -> str:
    SEP = "=" * 68
    lines = ["", SEP, "  LLM-POWERED ENGINEERING LOG ANALYZER",
             f"  Report ID : {summary.report_id}",
             f"  Source    : {summary.source_file}",
             f"  Mode      : {summary.analysis_mode}",
             f"  Generated : {summary.generated_at.strftime('%Y-%m-%d %H:%M:%S')}",
             SEP, "",
             "-- STATISTICS --------------------------------------------------",
             f"  Lines Parsed : {summary.total_lines_parsed:,}",
             f"  Events Found : {summary.total_events_found}",
             f"  CRITICAL     : {summary.critical_count}",
             f"  HIGH         : {summary.high_count}",
             f"  MEDIUM       : {summary.medium_count}",
             "", "-- RULE-BASED SUMMARY (Factual - Directly Observed) -----------",
             f"  {summary.rule_based_summary}"]

    if summary.top_failure_patterns:
        lines += ["", "-- TOP FAILURE PATTERNS ----------------------------------------"]
        for pat in summary.top_failure_patterns:
            lines.append(f"  * {pat}")

    if summary.events:
        lines += ["", f"-- EVENTS ({len(summary.events)}) -------------------------------------------"]
        icons = {Severity.CRITICAL: "[CRIT]", Severity.HIGH: "[HIGH]",
                 Severity.MEDIUM: "[MED] ", Severity.LOW: "[LOW] ", Severity.INFO: "[INFO]"}
        for evt in summary.events[:30]:
            icon = icons.get(evt.severity, "[    ]")
            lines.append(f"  {icon} L{evt.line_number:>5}  {evt.event_type.value:<20}  {evt.description[:60]}")
        if len(summary.events) > 30:
            lines.append(f"  ... and {len(summary.events) - 30} more events")

    if summary.groups:
        lines += ["", f"-- FAILURE GROUPS ({len(summary.groups)}) -------------------------------------"]
        for grp in summary.groups:
            lines += ["", f"  [{grp.severity.value}] {grp.group_name}",
                      f"    Events: {grp.event_count}  |  Type: {grp.primary_event_type.value}",
                      f"    Cause:  {grp.suspected_cause[:100]}"]

    lines += ["", "-- IMMEDIATE ACTIONS (Rule-Based Recommendations) ---------------"]
    for i, action in enumerate(summary.immediate_actions, 1):
        lines += ["", f"  {i}. {action}"]

    if summary.llm_analysis:
        la = summary.llm_analysis
        lines += ["", f"-- LLM HYPOTHESIS (Provider: {la.provider} | Model: {la.model}) -----",
                  f"  {la.hypothesis_disclaimer}", "", "  PRIMARY HYPOTHESIS:", f"  {la.primary_hypothesis}"]
        if la.alternative_hypotheses:
            lines += ["", "  ALTERNATIVE HYPOTHESES:"]
            for h in la.alternative_hypotheses:
                lines.append(f"    * {h}")
        if la.investigation_steps:
            lines += ["", "  INVESTIGATION STEPS (to validate/refute hypothesis):"]
            for i, step in enumerate(la.investigation_steps, 1):
                lines.append(f"    {i}. {step}")

    lines += ["", SEP, ""]
    return "\n".join(lines)


def save_json(summary: IncidentSummary, output_path: "str | Path") -> Path:
    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    data = summary.model_dump(mode="json")
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return p


def save_html(summary: IncidentSummary, output_path: "str | Path") -> Path:
    p = Path(output_path)
    p.parent.mkdir(parents=True, exist_ok=True)

    crit_color = "#f85149" if summary.critical_count > 0 else "#3fb950"
    ts = summary.generated_at.strftime("%Y-%m-%d %H:%M:%S")

    # Events table
    if summary.events:
        rows = []
        for evt in summary.events:
            color = _SEV_COLORS.get(evt.severity.value, "#8b949e")
            rows.append(
                f"<tr><td><span class='badge' style='background:{color}'>{evt.severity.value}</span></td>"
                f"<td>{evt.event_type.value}</td>"
                f"<td style='font-family:monospace;font-size:11px'>{evt.component}</td>"
                f"<td>{evt.line_number}</td>"
                f"<td style='font-size:12px'>{evt.description[:80]}</td></tr>"
            )
        events_html = ("<table><thead><tr><th>Severity</th><th>Type</th>"
                       "<th>Component</th><th>Line</th><th>Description</th></tr></thead>"
                       "<tbody>" + "".join(rows) + "</tbody></table>")
    else:
        events_html = '<p class="muted">No failure events detected.</p>'

    # Groups
    if summary.groups:
        cards = []
        for grp in summary.groups:
            color = _SEV_COLORS.get(grp.severity.value, "#8b949e")
            cards.append(
                f"<div class='card' style='border-left-color:{color}'>"
                f"<strong><span class='badge' style='background:{color}'>{grp.severity.value}</span> "
                f"{grp.group_name}</strong>"
                f"<p>Events: {grp.event_count} | Type: {grp.primary_event_type.value}</p>"
                f"<p><em>{grp.suspected_cause}</em></p></div>"
            )
        groups_html = "\n".join(cards)
    else:
        groups_html = '<p class="muted">No failure groups formed.</p>'

    # LLM section
    if summary.llm_analysis:
        la = summary.llm_analysis
        alt_items = "".join(f"<li>{h}</li>" for h in la.alternative_hypotheses)
        step_items = "".join(f"<li>{s}</li>" for s in la.investigation_steps)
        llm_html = (
            f"<div class='disc'>WARNING: LLM HYPOTHESIS DISCLAIMER<br>{la.hypothesis_disclaimer}<br>"
            f"<small>Provider: {la.provider} | Model: {la.model}</small></div>"
            f"<h3>Primary Hypothesis</h3><div class='card'><p>{la.primary_hypothesis}</p></div>"
            f"<h3>Alternative Hypotheses</h3><ul>{alt_items}</ul>"
            f"<h3>Investigation Steps</h3><ol>{step_items}</ol>"
        )
    else:
        llm_html = '<p class="muted">No LLM analysis. Run with --llm mock for offline demo.</p>'

    actions_html = "".join(f"<li>{a}</li>" for a in summary.immediate_actions)
    patterns_html = "".join(f"<li>{pat}</li>" for pat in summary.top_failure_patterns) or \
                    '<li class="muted">No patterns detected</li>'

    html = "\n".join([
        "<!DOCTYPE html>", '<html lang="en">', "<head>",
        '<meta charset="UTF-8">',
        f"<title>Log Analysis Report - {summary.report_id}</title>",
        f"<style>{_CSS}</style>", "</head>", "<body>",
        "<h1>Engineering Log Analysis Report</h1>",
        f'<p class="meta">Report: <strong>{summary.report_id}</strong> | '
        f'Source: <strong>{summary.source_file}</strong> | '
        f'Mode: {summary.analysis_mode} | {ts}</p>',
        '<div class="stats">',
        f'<div class="stat"><div class="stat-num">{summary.total_lines_parsed:,}</div>'
        f'<div class="stat-label">Lines Parsed</div></div>',
        f'<div class="stat"><div class="stat-num">{summary.total_events_found}</div>'
        f'<div class="stat-label">Events Found</div></div>',
        f'<div class="stat"><div class="stat-num" style="color:{crit_color}">{summary.critical_count}</div>'
        f'<div class="stat-label">Critical</div></div>',
        f'<div class="stat"><div class="stat-num" style="color:#ffa657">{summary.high_count}</div>'
        f'<div class="stat-label">High</div></div>',
        "</div>",
        "<h2>Rule-Based Summary (Factual)</h2>",
        f'<div class="sbox">{summary.rule_based_summary}</div>',
        "<h2>Top Failure Patterns</h2>", f"<ul>{patterns_html}</ul>",
        f"<h2>Failure Events ({len(summary.events)})</h2>", events_html,
        f"<h2>Failure Groups ({len(summary.groups)})</h2>", groups_html,
        "<h2>Immediate Actions (Rule-Based)</h2>", f"<ol>{actions_html}</ol>",
        "<h2>LLM Analysis (Hypotheses Only - Requires Validation)</h2>", llm_html,
        '<hr style="border-color:#30363d;margin:40px 0 20px;">',
        '<p class="muted">Generated by LLM-Powered Engineering Log Analyzer - AI Engineering Masterclass P1</p>',
        "</body>", "</html>",
    ])

    p.write_text(html, encoding="utf-8")
    return p
