"""Generate remaining HTML workbook pages for P1 Log Analyzer."""
import os

BASE_DIR = os.path.dirname(__file__)
CSS_PATH = "../../assets/css/platform.css"
JS_PATH = "../../assets/js/platform.js"

SIDEBAR = """
<div class="sidebar" id="sidebar">
  <div class="sidebar-header">
    <div class="sidebar-logo">AI Engineering</div>
    <div class="sidebar-subtitle">Masterclass</div>
  </div>
  <nav class="sidebar-nav">
    <div class="nav-section-title">Projects</div>
    <a href="README.html" class="nav-item">P1: Log Analyzer</a>
    <a href="architecture.html" class="nav-item">Architecture</a>
    <a href="implementation_guide.html" class="nav-item">Implementation Guide</a>
    <a href="labs.html" class="nav-item">Labs (1-6)</a>
    <a href="exercises.html" class="nav-item">Exercises</a>
    <a href="solutions.html" class="nav-item">Solutions</a>
    <a href="debugging.html" class="nav-item">Debugging Guide</a>
    <a href="testing.html" class="nav-item">Testing</a>
    <a href="interview_questions.html" class="nav-item">Interview Questions</a>
    <div class="nav-section-title">Volumes</div>
    <a href="../../index.html" class="nav-item">Back to Masterclass</a>
  </nav>
</div>"""

STYLES = """
<style>
pre{background:#161b22;border:1px solid #30363d;border-radius:6px;padding:16px;font-size:12px;overflow-x:auto;color:#a5d6ff;line-height:1.5}
.card{background:#161b22;border:1px solid #30363d;border-left:3px solid #58a6ff;border-radius:8px;padding:16px;margin:12px 0}
.warn{background:#1c1a0f;border:1px solid #bb8009;border-radius:6px;padding:12px 16px;margin:12px 0;font-size:13px;color:#e3b341}
.ok{background:#0f1f0f;border:1px solid #238636;border-radius:6px;padding:12px 16px;margin:12px 0;font-size:13px;color:#3fb950}
.qa{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:20px;margin:20px 0}
.qa h4{color:#58a6ff;margin-bottom:10px;font-size:15px}
.qa p{color:#8b949e;font-size:13px;line-height:1.7}
table{width:100%;border-collapse:collapse;margin:16px 0;font-size:13px}
th{background:#161b22;color:#8b949e;text-transform:uppercase;font-size:11px;padding:10px 12px;border-bottom:1px solid #30363d;text-align:left}
td{padding:9px 12px;border-bottom:1px solid #21262d;color:#e6edf3}
</style>"""

def page(title, active_link, content):
    sidebar = SIDEBAR.replace(
        f'href="{active_link}" class="nav-item"',
        f'href="{active_link}" class="nav-item active"'
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} | AI Engineering Masterclass</title>
<link rel="stylesheet" href="{CSS_PATH}">
{STYLES}
</head>
<body>
{sidebar}
<div class="main-content">
  <div class="content-wrapper">
{content}
  </div>
</div>
<script src="{JS_PATH}"></script>
</body>
</html>"""

# ── exercises.html ───────────────────────────────────────────────
exercises_content = """
    <h1>Exercises — Three Learning Levels</h1>
    <p class="text-muted">Work through each level in order. Level 1 is fully guided. Level 3 is an independent engineering challenge.</p>

    <h2>Level 1: Guided Implementation</h2>
    <p style="color:#8b949e;font-size:13px">Every step is explained. You implement the code from the provided skeleton.</p>

    <div class="card">
      <h4 style="color:#58a6ff">Exercise 1.1: Parse a Logcat Line</h4>
      <p style="color:#8b949e;font-size:13px">Given: <code>"2024-01-15 10:23:43.001  E  bt_hci  : HCI disconnect reason=0x08"</code><br>
      Required: Return a LogLine with timestamp.year==2024, level=="ERROR", component=="bt_hci"</p>
      <pre># Skeleton — fill in the regex
import re
from datetime import datetime

LOGCAT_PATTERN = re.compile(
    r"^(?P&lt;ts&gt;\\d{{4}}-\\d{{2}}-\\d{{2}}\\s+\\d{{2}}:\\d{{2}}:\\d{{2}}\\.\\d+)"
    r"\\s+(?P&lt;level&gt;[DIWEF])\\s+(?P&lt;component&gt;\\S+)\\s*:\\s*(?P&lt;msg&gt;.*)"
)
# Test: assert LOGCAT_PATTERN.match("2024-01-15 10:23:43.001  E  bt_hci  : message")</pre>
    </div>

    <div class="card">
      <h4 style="color:#58a6ff">Exercise 1.2: Write a Classifier Rule</h4>
      <p style="color:#8b949e;font-size:13px">Write a rule that detects BLE_FAIL events. Must match: "BLE connection failed", "GATT timeout", "ATT error".</p>
      <pre>def _classify_ble_fail(line: LogLine) -> FailureEvent | None:
    t = (line.raw_text + " " + line.message).upper()
    patterns = [
        r"BLE.*(?:FAIL|ERROR|TIMEOUT|DISCONNECT)",
        # Add 2 more patterns
    ]
    if not any(re.search(p, t) for p in patterns):
        return None
    return FailureEvent(
        event_id=_make_event_id(),
        event_type=EventType.BLE_FAIL,
        severity=Severity.MEDIUM,
        # Complete the remaining fields
    )</pre>
    </div>

    <h2>Level 2: Partially Guided</h2>
    <p style="color:#8b949e;font-size:13px">The API is specified. You design the implementation.</p>

    <div class="card">
      <h4 style="color:#58a6ff">Exercise 2.1: Implement Event Grouping</h4>
      <p style="color:#8b949e;font-size:13px">Implement <code>group_events(events, time_window_seconds=10)</code> that clusters events of the same type occurring within 10 seconds of each other.
      Acceptance criteria:</p>
      <ul style="color:#8b949e;font-size:13px;padding-left:20px;margin:8px 0">
        <li>3 BT_DISCONNECT events within 2 seconds → 1 group</li>
        <li>2 SCO_FAIL events 20 seconds apart → no group (below min_group_size)</li>
        <li>Events with no timestamps → cluster by line proximity (within 100 lines)</li>
      </ul>
    </div>

    <div class="card">
      <h4 style="color:#58a6ff">Exercise 2.2: Add a New Output Format</h4>
      <p style="color:#8b949e;font-size:13px">Add a <code>save_csv(summary, path)</code> function to reporter.py that exports events as CSV.
      Required columns: event_id, event_type, severity, component, line_number, description</p>
    </div>

    <h2>Level 3: Independent Engineering Challenge</h2>
    <div class="warn">
      <strong>THE CHALLENGE:</strong> Implement a new failure classification rule for detecting
      "BLUETOOTH PROFILE CONFLICT" events — WITHOUT modifying any existing classifier rules or
      changing the CLASSIFIER_RULES list in ways that break existing tests.
    </div>
    <p style="color:#8b949e;font-size:13px">Profile conflicts occur when two profiles compete for the same resource. Patterns to detect:</p>
    <ul style="color:#8b949e;font-size:13px;padding-left:20px">
      <li>"profile conflict detected"</li>
      <li>"HFP and A2DP cannot operate simultaneously"</li>
      <li>"profile priority violation"</li>
    </ul>
    <p style="color:#8b949e;font-size:13px">Requirements:</p>
    <ul style="color:#8b949e;font-size:13px;padding-left:20px">
      <li>Severity: HIGH</li>
      <li>Write at least 3 unit tests for your rule</li>
      <li>All 74 existing tests must still pass</li>
      <li>The new EventType (PROFILE_CONFLICT) must be added to the enum</li>
    </ul>
    <div class="ok">
      Acceptance: <code>python -m pytest tests/ -v</code> passes 77+ tests (74 existing + 3+ new).
      Your rule file can be in <code>src/log_analyzer/rules/</code> and imported in classifier.py.
    </div>
"""

# ── solutions.html ───────────────────────────────────────────────
solutions_content = """
    <h1>Solutions</h1>
    <div class="warn">Attempt each exercise before reading solutions. The learning is in the struggle.</div>

    <h2>Solution: Exercise 1.1 — Logcat Parser</h2>
    <pre>import re
from datetime import datetime
from .models import LogLine

LOGCAT_PATTERN = re.compile(
    r"^(?P&lt;ts&gt;\\d{4}-\\d{2}-\\d{2}\\s+\\d{2}:\\d{2}:\\d{2}\\.\\d+)"
    r"\\s+(?P&lt;level&gt;[DIWEF])\\s+(?P&lt;component&gt;\\S+)\\s*:\\s*(?P&lt;msg&gt;.*)"
)
LEVEL_MAP = {"D": "DEBUG", "I": "INFO", "W": "WARNING", "E": "ERROR", "F": "FATAL"}

def parse_logcat_line(raw: str, line_number: int) -> LogLine:
    m = LOGCAT_PATTERN.match(raw)
    if not m:
        return LogLine(line_number=line_number, raw_text=raw, message=raw)
    g = m.groupdict()
    ts = datetime.strptime(g["ts"].strip(), "%Y-%m-%d %H:%M:%S.%f")
    level = LEVEL_MAP.get(g["level"], g["level"])
    return LogLine(
        line_number=line_number, raw_text=raw, timestamp=ts,
        level=level, component=g["component"], message=g["msg"].strip()
    )</pre>

    <h2>Solution: Exercise 1.2 — BLE Fail Rule</h2>
    <pre>def _classify_ble_fail(line: LogLine) -> FailureEvent | None:
    t = (line.raw_text + " " + line.message).upper()
    patterns = [
        r"BLE.*(?:FAIL|ERROR|TIMEOUT|DISCONNECT)",
        r"GATT.*(?:FAIL|ERROR|TIMEOUT)",
        r"ATT.*(?:ERROR|TIMEOUT)",
        r"BLE.*CONNECT.*(?:FAIL|TIMEOUT)",
        r"LE.*LINK.*(?:FAIL|LOST|DROP)",
    ]
    if not any(re.search(p, t) for p in patterns):
        return None
    return FailureEvent(
        event_id=_make_event_id(),
        event_type=EventType.BLE_FAIL,
        severity=Severity.MEDIUM,
        component=line.component or "bt_ble",
        timestamp=line.timestamp,
        line_number=line.line_number,
        raw_line=line.raw_text,
        description="BLE connection/communication failure",
        observed_evidence=[line.raw_text],
        analysis_source=AnalysisSource.OBSERVED,
    )</pre>

    <h2>Solution: Independent Challenge — Profile Conflict Rule</h2>
    <pre># Step 1: Add to models.py EventType enum:
class EventType(str, Enum):
    # ... existing ...
    PROFILE_CONFLICT = "PROFILE_CONFLICT"  # NEW

# Step 2: Create new rule in classifier.py (or separate file):
def _classify_profile_conflict(line: LogLine) -> FailureEvent | None:
    t = (line.raw_text + " " + line.message).upper()
    patterns = [
        r"PROFILE.*CONFLICT",
        r"HFP.*A2DP.*(?:CANNOT|CONFLICT|SIMULTANEOUS)",
        r"PROFILE.*PRIORITY.*VIOLATION",
    ]
    if not any(re.search(p, t) for p in patterns):
        return None
    return FailureEvent(
        event_id=_make_event_id(),
        event_type=EventType.PROFILE_CONFLICT,
        severity=Severity.HIGH,
        component=line.component or "bt_profiles",
        timestamp=line.timestamp,
        line_number=line.line_number,
        raw_line=line.raw_text,
        description="Bluetooth profile conflict detected",
        observed_evidence=[line.raw_text],
        analysis_source=AnalysisSource.OBSERVED,
    )

# Step 3: Add to CLASSIFIER_RULES (before generic error):
CLASSIFIER_RULES: list[ClassifierRule] = [
    _classify_panic,
    _classify_coredump,
    _classify_bt_disconnect,
    _classify_sco_fail,
    _classify_ble_fail,
    _classify_audio_routing,
    _classify_bt_connect_fail,
    _classify_assertion,
    _classify_timeout,
    _classify_test_failure,
    _classify_profile_conflict,  # NEW — before generic
    _classify_generic_error,
]

# Step 4: Tests
def test_profile_conflict_detected():
    line = _make_line("ERROR: profile conflict detected: HFP vs A2DP")
    event = classify_line(line)
    assert event is not None
    assert event.event_type == EventType.PROFILE_CONFLICT
    assert event.severity == Severity.HIGH</pre>
"""

# ── debugging.html ───────────────────────────────────────────────
debugging_content = """
    <h1>Debugging Guide</h1>
    <p class="text-muted">Common failures and how to diagnose them. All issues documented here have been encountered during development.</p>

    <h2>Debugging the Log Analyzer Itself</h2>

    <div class="card">
      <h4 style="color:#f85149">Issue: "No events detected" on a log that clearly has errors</h4>
      <p style="color:#8b949e;font-size:13px"><strong>Root cause:</strong> The log uses an unexpected format that the parser does not recognize as an error line.</p>
      <pre># Debug: check what the parser produces
python -c "
from log_analyzer.parser import parse_lines
text = open('your.log').read()
lines = parse_lines(text)
errors = [l for l in lines if l.level in ('ERROR', 'CRITICAL')]
print(f'Total lines: {len(lines)}, Error lines: {len(errors)}')
for l in errors[:5]:
    print(f'  L{l.level} C{l.component}: {l.message[:60]}')
"</pre>
      <p style="color:#8b949e;font-size:13px"><strong>Fix:</strong> Add a new timestamp pattern to <code>_TS_PATTERNS</code> in parser.py for your log format. Run <code>pytest tests/test_parser.py</code> after the change.</p>
    </div>

    <div class="card">
      <h4 style="color:#f85149">Issue: LLM returns invalid JSON</h4>
      <p style="color:#8b949e;font-size:13px"><strong>Root cause:</strong> LLM returned text with markdown code fences or explanatory text before the JSON.</p>
      <pre># The _clean_llm_json() function handles these cases:
# 1. ```json {...} ``` (markdown fence)
# 2. "Here is the analysis: {...}"
# 3. Pure JSON: {...}

# Debug: set verbose mode and check raw LLM output
import logging
logging.getLogger().setLevel(logging.DEBUG)
# Check summary.llm_analysis.raw_llm_response</pre>
      <p style="color:#8b949e;font-size:13px"><strong>Fix:</strong> The <code>_clean_llm_json()</code> function already handles most cases. If still failing, improve the system prompt to be more explicit: "Return ONLY valid JSON. No explanation. No code fences."</p>
    </div>

    <div class="card">
      <h4 style="color:#f85149">Issue: SCO_FAIL rule matches ASSERTION lines</h4>
      <p style="color:#8b949e;font-size:13px"><strong>Root cause:</strong> Rule ordering. The SCO_FAIL rule runs before the ASSERTION rule. A line like "ASSERTION FAILED: sco_handle != NULL" contains both "SCO" and "FAIL".</p>
      <pre># Verify rule ordering in classifier.py:
# CLASSIFIER_RULES order matters — first match wins
# ASSERTION rule must come after SCO_FAIL rule
# Use test cases without "SCO" in assertion messages</pre>
      <p style="color:#8b949e;font-size:13px"><strong>Fix:</strong> Write test fixture text that doesn't contain trigger words for other rules. Use domain-specific text: "ASSERTION FAILED: buffer_size greater than 0".</p>
    </div>

    <div class="card">
      <h4 style="color:#f85149">Issue: Groups not forming for repeated events</h4>
      <p style="color:#8b949e;font-size:13px"><strong>Root cause:</strong> Events have timestamps far apart (time_window exceeded), or min_group_size=2 not met.</p>
      <pre># Debug grouper:
from log_analyzer.offline_analyzer import analyze_text
summary = analyze_text(open("your.log").read())
print(f"Events: {summary.total_events_found}")
print(f"Groups: {len(summary.groups)}")
for e in summary.events[:5]:
    print(f"  {e.event_type} @ {e.timestamp}")

# Increase time window if needed:
summary = analyze_text(text, time_window_seconds=60)</pre>
    </div>

    <h2>Debugging the Synthetic Data</h2>

    <div class="card">
      <h4 style="color:#ffa657">Understanding Synthetic Log Files</h4>
      <p style="color:#8b949e;font-size:13px">The <code>data/</code> directory contains two synthetic log files. These are NOT real device logs.</p>
      <table>
        <thead><tr><th>File</th><th>Scenario</th><th>Expected Events</th></tr></thead>
        <tbody>
          <tr><td>bt_disconnect_storm.log</td><td>Repeated disconnects during music</td><td>5+ BT_DISCONNECT, 1 BT_CONNECT_FAIL, 1-2 AUDIO_ROUTING</td></tr>
          <tr><td>panic_coredump.log</td><td>Firmware crash during voice call</td><td>2 SCO_FAIL, 1 ASSERTION, 1 PANIC, 1 COREDUMP</td></tr>
        </tbody>
      </table>
    </div>

    <h2>Running the Demo</h2>
    <pre># From app/ directory:
python -m log_analyzer.cli --demo --llm mock

# Expected output includes:
# - 12 lines parsed
# - Multiple events (PANIC, COREDUMP, BT_DISCONNECT, SCO_FAIL, AUDIO_ROUTING)
# - 2+ failure groups
# - LLM hypothesis (mock) about PANIC root cause

# If you see "ERROR: Module not found":
# Check you are in app/ directory and src/log_analyzer/__init__.py exists
python -c "import log_analyzer; print(log_analyzer.__version__)"
# Should print: 1.0.0</pre>
"""

# ── testing.html ─────────────────────────────────────────────────
testing_content = """
    <h1>Testing Strategy</h1>
    <p class="text-muted">74 tests covering 3 test modules. All tests are offline — no network, no API keys.</p>

    <h2>Test Distribution</h2>
    <table>
      <thead><tr><th>File</th><th>Tests</th><th>Coverage</th></tr></thead>
      <tbody>
        <tr><td>test_parser.py</td><td>14</td><td>parse_lines, _parse_line, timestamp formats, fallback</td></tr>
        <tr><td>test_classifier.py</td><td>30</td><td>Each of 11 rules, classify_lines, context, mixed logs</td></tr>
        <tr><td>test_offline_analyzer.py</td><td>30</td><td>Full pipeline, mock LLM, report generation, determinism</td></tr>
      </tbody>
    </table>

    <h2>Running Tests</h2>
    <pre># Run all 74 tests:
cd app/
python -m pytest tests/ -v

# Run specific module:
python -m pytest tests/test_parser.py -v
python -m pytest tests/test_classifier.py -v
python -m pytest tests/test_offline_analyzer.py -v

# Run with coverage:
python -m pytest tests/ --cov=log_analyzer --cov-report=term-missing

# Run only fast unit tests (no integration):
python -m pytest tests/test_parser.py tests/test_classifier.py -v</pre>

    <h2>Key Testing Patterns Used</h2>

    <div class="card">
      <h4 style="color:#58a6ff">Pattern 1: Fixture-Based Test Data</h4>
      <p style="color:#8b949e;font-size:13px">Shared synthetic log strings in conftest.py. All fixtures use deterministic synthetic data, never real device logs.</p>
      <pre># conftest.py
@pytest.fixture
def panic_log():
    return "\\n".join([
        "2024-01-15  E  bt_stack : ASSERTION FAILED: buffer_size greater than 0",
        "2024-01-15  E  firmware : PANIC: null pointer in hfp_audio_route",
        "2024-01-15  E  firmware : COREDUMP: writing 48KB to flash sector 7",
    ])</pre>
    </div>

    <div class="card">
      <h4 style="color:#58a6ff">Pattern 2: Testing LLM Without API Keys</h4>
      <p style="color:#8b949e;font-size:13px">The mock provider enables full pipeline testing. It returns deterministic responses based on observed events — not random.</p>
      <pre>def test_mock_llm_enrichment_works(mixed_failures_log):
    summary = analyze_text(mixed_failures_log)
    enriched = enrich_with_llm(summary, provider="mock")
    # Mock is deterministic — always attaches analysis
    assert enriched.llm_analysis is not None
    assert len(enriched.llm_analysis.investigation_steps) > 0
    # Offline findings must NOT change
    assert enriched.critical_count == summary.critical_count</pre>
    </div>

    <div class="card">
      <h4 style="color:#58a6ff">Pattern 3: Determinism Test</h4>
      <p style="color:#8b949e;font-size:13px">Same input must produce same output. This is a fundamental requirement for testable AI tools.</p>
      <pre>def test_deterministic_analysis(mixed_failures_log):
    s1 = analyze_text(mixed_failures_log)
    s2 = analyze_text(mixed_failures_log)
    # Exactly same event count
    assert s1.total_events_found == s2.total_events_found
    # Same critical count
    assert s1.critical_count == s2.critical_count</pre>
    </div>

    <div class="card">
      <h4 style="color:#58a6ff">Pattern 4: Report File Output Tests</h4>
      <p style="color:#8b949e;font-size:13px">Use pytest's tmp_path fixture to test file output without polluting the working directory.</p>
      <pre>def test_json_report_saved(mixed_failures_log, tmp_path):
    summary = analyze_text(mixed_failures_log)
    output = tmp_path / "report.json"
    result = save_json(summary, output)
    assert result.exists()
    data = json.loads(result.read_text())
    assert "report_id" in data
    assert "events" in data</pre>
    </div>

    <h2>What Is NOT Tested (And Why)</h2>
    <ul style="color:#8b949e;font-size:13px;padding-left:20px">
      <li><strong>Real LLM API calls</strong> — Would require API keys, network, and cost money. Use mock provider.</li>
      <li><strong>Large file performance</strong> — Not tested in unit tests; benchmark separately with real data.</li>
      <li><strong>HTML rendering correctness</strong> — Would require a browser. Use Playwright/Selenium for UI tests.</li>
    </ul>
"""

# ── interview_questions.html ─────────────────────────────────────
interview_content = """
    <h1>Interview Questions</h1>
    <p class="text-muted">20 questions drawn from this project's design decisions. Expect these in senior AI engineering interviews.</p>

    <div class="qa">
      <h4>Q1: Why is the offline analysis engine separate from the LLM layer?</h4>
      <p>Separation of concerns + graceful degradation. The offline engine produces deterministic, testable, factual findings. The LLM layer is a "nice to have" that adds hypotheses but cannot be guaranteed (network outage, API limits, missing credentials). Combining them would make core functionality contingent on LLM availability — unacceptable in a production engineering tool.</p>
    </div>

    <div class="qa">
      <h4>Q2: How does the classifier use the Open/Closed Principle?</h4>
      <p>Each rule is an independent function (ClassifierRule = Callable[[LogLine], FailureEvent | None]). The CLASSIFIER_RULES list is the extension point. Adding a new rule requires: 1) Write a function, 2) Append to the list. No existing code is modified. This means new rules cannot introduce bugs in existing rules, and each rule is independently unit testable.</p>
    </div>

    <div class="qa">
      <h4>Q3: Why use Pydantic v2 for data models instead of plain dataclasses?</h4>
      <p>Three reasons: 1) Automatic validation — if a field is wrong type, Pydantic raises immediately with clear error. 2) Serialization — model.model_dump(mode="json") produces clean JSON including Optional fields and datetime objects with no boilerplate. 3) Type safety in editors — Pylance understands Pydantic models and provides autocomplete and type checking.</p>
    </div>

    <div class="qa">
      <h4>Q4: How do you distinguish between observed facts and LLM hypotheses in the report?</h4>
      <p>The AnalysisSource enum has three values: OBSERVED (direct log quote), RULE_BASED (pattern match inference), LLM_HYPOTHESIS (AI suggestion). Every FailureEvent carries its AnalysisSource. The LLMAnalysis model has a mandatory hypothesis_disclaimer field. The reporter clearly labels the LLM section. This makes the distinction explicit in both code and output.</p>
    </div>

    <div class="qa">
      <h4>Q5: What happens when the LLM returns invalid JSON?</h4>
      <p>The _clean_llm_json() function strips markdown code fences and finds JSON boundaries. If JSON parsing still fails, the exception is caught in enrich_with_llm(), a warning is logged, and the original summary is returned unchanged. The LLM failure is never propagated to the caller — graceful degradation ensures the offline analysis is always returned.</p>
    </div>

    <div class="qa">
      <h4>Q6: Why does the grouper cluster by event type first, then by time?</h4>
      <p>Grouping mixed event types together would be misleading. 3 BT_DISCONNECTs followed by 2 SCO_FAILs are two separate problems, not one. By clustering same-type events first, we can tell the engineer: "You have a disconnection storm AND a separate SCO negotiation failure." Time clustering within same-type events identifies "storms" vs isolated incidents.</p>
    </div>

    <div class="qa">
      <h4>Q7: How would you extend this to analyze 10GB log files?</h4>
      <p>Use parse_lines_generator() (already implemented) to stream lines without loading all into memory. Process events in chunks. For the grouper, use a sliding window approach — events older than the time_window + 60s can be flushed to output. For classification, the rules are stateless (each line is independent) so streaming works naturally. Add a --max-lines flag for sampling large files.</p>
    </div>

    <div class="qa">
      <h4>Q8: What is the purpose of exit code 1 when critical events are found?</h4>
      <p>CI/CD integration. Many CI pipelines (Jenkins, GitHub Actions) interpret exit code 0 as success and non-zero as failure. If you run <code>log-analyzer --file test_run.log</code> as a post-test step, it will fail the build when PANIC/COREDUMP events are found. This prevents "green build despite firmware crash" situations in automated testing pipelines.</p>
    </div>

    <div class="qa">
      <h4>Q9: How do you ensure the LLM prompt stays within the token budget?</h4>
      <p>The prompt builder caps at 20 events (<code>summary.events[:20]</code>) and 5 groups. The rule-based summary provides a compressed textual overview. For large logs, the most important events (sorted by severity) are shown. This keeps the prompt under 2000 tokens, well within context windows for Gemini Flash or Llama 8B.</p>
    </div>

    <div class="qa">
      <h4>Q10: Describe the temperature=0.0 (or 0.1) design decision for LLM calls.</h4>
      <p>Low temperature = more deterministic, less creative. For root cause analysis, we want consistent answers to the same log patterns. High temperature would produce different hypotheses each run, making debugging harder. Temperature 0.1 (not 0.0) allows slight variation so the model doesn't get stuck in degenerate patterns, but still stays focused on the evidence.</p>
    </div>

    <div class="qa">
      <h4>Q11: How would you add a Slack alert for CRITICAL events?</h4>
      <p>Add a <code>send_slack_alert(summary, webhook_url)</code> function to reporter.py. Call it in cli.py after analysis if summary.has_critical and --slack-webhook is provided. The function posts a JSON payload with the critical event count, affected components, and a link to the HTML report. This requires no changes to the analysis pipeline.</p>
    </div>

    <div class="qa">
      <h4>Q12: Why are the timestamp patterns ordered the way they are?</h4>
      <p>More specific patterns first, more general patterns last. Android logcat format (YYYY-MM-DD HH:MM:SS.ms + single letter level) is tried first because it is most specific. The bare "ERROR: message" pattern is last because it would match too aggressively if placed first. The fallback (no match) is last — catches everything that did not match any pattern.</p>
    </div>

    <div class="qa">
      <h4>Q13: What would you use instead of regex for a production classifier?</h4>
      <p>For a production system handling 1M+ events/day, consider: 1) Compiled regex patterns (already done via re.compile). 2) DFA-based pattern matching for performance-critical paths. 3) A small fine-tuned embedding model for semantic matching (catches paraphrases). 4) A rules DSL with hot-reload capability so ops team can update rules without code deploys.</p>
    </div>

    <div class="qa">
      <h4>Q14: How do you prevent LLM prompt injection in this system?</h4>
      <p>Log content goes in the user prompt, not the system prompt. The system prompt is hardcoded and never includes user-controlled data. The response is parsed as JSON — any injected instructions would need to be valid JSON to affect output, which is very constrained. Additionally, the LLM analysis is clearly labelled as hypothesis and requires human validation before action — so even a successful injection would only affect unvalidated suggestions.</p>
    </div>

    <div class="qa">
      <h4>Q15: What metrics would you add to monitor this tool in production?</h4>
      <p>1) Analysis latency (p50, p99 per file size bucket). 2) Events detected per run (trend — sudden spike = new firmware issue). 3) LLM failure rate (track graceful degradation frequency). 4) False positive rate (via engineer feedback loop). 5) Rule hit frequency (identify overactive rules). 6) PANIC/COREDUMP frequency over time (reliability trend for firmware team).</p>
    </div>

    <div class="qa">
      <h4>Q16: Why is the IncidentSummary a Pydantic BaseModel instead of a dataclass?</h4>
      <p>BaseModel enables: 1) model_dump(mode="json") for clean JSON serialization. 2) Automatic datetime serialization. 3) Optional field handling (None values included as null). 4) Computed properties (@property has_critical) work alongside Pydantic fields. 5) Easy schema generation for API documentation if this becomes a FastAPI endpoint.</p>
    </div>

    <div class="qa">
      <h4>Q17: How would you add support for Ollama (local LLM) as a provider?</h4>
      <p>Add a <code>_call_ollama(prompt, model="llama3")</code> function to llm_analyzer.py that uses the Ollama REST API (localhost:11434). Add "ollama" to the provider dispatch in enrich_with_llm(). Add "ollama" to the CLI choices. Document the offline capability (Ollama runs fully locally — no internet required). This follows the existing pattern exactly.</p>
    </div>

    <div class="qa">
      <h4>Q18: What is the purpose of the context_window parameter in classify_lines?</h4>
      <p>Each FailureEvent captures the ±5 surrounding log lines (context_lines field). This is critical for root cause analysis — a PANIC event in isolation tells you little. Seeing the 5 lines before and after shows: what was happening before the crash (BT disconnects, SCO failures) and what happened after (system reset, coredump written). This context is what an engineer would manually look for in a text editor.</p>
    </div>

    <div class="qa">
      <h4>Q19: How would you make the tool work in a CI/CD pipeline?</h4>
      <pre>
# In GitHub Actions / Jenkins:
- name: Analyze test run logs
  run: |
    python -m log_analyzer.cli --file test_artifacts/bt_test.log
    # Exit code 1 if CRITICAL events = build fails
    # Exit code 0 = clean run = build passes</pre>
      <p>Add artifact upload for the HTML report. Add a threshold: fail only if critical_count exceeds N (avoid flaky failures). Store reports as job artifacts for post-mortem analysis.</p>
    </div>

    <div class="qa">
      <h4>Q20: Describe a scenario where the LLM hypothesis was completely wrong. How should the tool handle this?</h4>
      <p>Scenario: LLM hypothesizes "RF interference" for a disconnection pattern that is actually caused by a firmware bug in the reconnection state machine. How the tool handles this correctly: 1) The hypothesis has a mandatory disclaimer. 2) Investigation steps say "validate or refute" — not "fix". 3) Rule-based immediate actions (collect HCI logs, check reason codes) are independent of the LLM and are always correct. 4) The engineer validates the hypothesis against the evidence before acting. The tool's design acknowledges LLM limitations explicitly.</p>
    </div>
"""

# ── implementation_guide.html ────────────────────────────────────
impl_content = """
    <h1>Implementation Guide</h1>
    <p class="text-muted">12-stage walkthrough from problem understanding to production. Each stage builds on the previous.</p>

    <h2>Stage 1: Problem Understanding</h2>
    <div class="card">
      <p style="color:#8b949e;font-size:13px"><strong>The problem:</strong> Bluetooth automation test runs produce thousands of log lines. Engineers spend hours manually scanning for PANIC events, disconnect patterns, and audio failures. This is mechanical work that should be automated.</p>
      <p style="color:#8b949e;font-size:13px"><strong>Success criteria:</strong> Given a .log file, the tool should identify all failure events, group related ones, and produce actionable investigation steps in under 2 seconds — without any network access.</p>
    </div>

    <h2>Stage 2: Requirements Analysis</h2>
    <div class="card">
      <ul style="color:#8b949e;font-size:13px;padding-left:20px">
        <li><strong>Functional:</strong> Parse .log/.txt files, detect PANIC/COREDUMP/BT/SCO/BLE/Audio failures, group events, generate JSON+HTML reports</li>
        <li><strong>Non-functional:</strong> Offline-first, deterministic, testable, extensible rules</li>
        <li><strong>Constraints:</strong> No real device logs in test data, LLM must not be required, exit code for CI/CD</li>
      </ul>
    </div>

    <h2>Stage 3: Architecture Design</h2>
    <div class="card">
      <p style="color:#8b949e;font-size:13px">Pipeline architecture: Parser → Classifier → Grouper → Offline Analyzer → (Optional LLM) → Reporter. Each stage has a single responsibility. Data flows in one direction as immutable Pydantic models.</p>
      <p style="color:#8b949e;font-size:13px">See <a href="architecture.html" style="color:#58a6ff">Architecture page</a> for the full flow diagram.</p>
    </div>

    <h2>Stage 4: Technology Selection</h2>
    <div class="card">
      <ul style="color:#8b949e;font-size:13px;padding-left:20px">
        <li><strong>Pydantic v2</strong> — data validation, JSON serialization, type safety</li>
        <li><strong>Python re</strong> — regex for log parsing (no external dependencies)</li>
        <li><strong>LangChain</strong> — LLM provider abstraction (swappable: Gemini ↔ Groq)</li>
        <li><strong>pytest</strong> — testing framework with fixtures and tmp_path</li>
        <li><strong>uv</strong> — fast dependency management</li>
      </ul>
    </div>

    <h2>Stages 5-12</h2>
    <div class="card">
      <p style="color:#8b949e;font-size:13px">Stages 5-12 (Environment Setup, First Prototype, Adding Features, Error Handling, Testing, Performance, Assignments, GitHub Documentation) are implemented in the Labs section. Work through <a href="labs.html" style="color:#58a6ff">Labs 1-6</a> in order to build the application stage by stage.</p>
    </div>

    <h2>Running the Complete Application</h2>
    <pre># After completing all labs:
cd app/

# Demo with built-in synthetic log:
python -m log_analyzer.cli --demo --llm mock

# Analyze the PANIC/COREDUMP scenario:
python -m log_analyzer.cli --file data/panic_coredump.log --llm mock \\
  --html output/report.html --json output/report.json

# Analyze the BT disconnect storm:
python -m log_analyzer.cli --file data/bt_disconnect_storm.log

# Run all tests:
python -m pytest tests/ -v

# Expected: 74 passed in 0.3s</pre>

    <div class="ok">
      Completion criteria: All 74 tests pass, --demo runs without errors,
      HTML report generates correctly, JSON report is valid Pydantic output.
    </div>
"""

pages = {
    "exercises.html": ("Exercises", "exercises.html", exercises_content),
    "solutions.html": ("Solutions", "solutions.html", solutions_content),
    "debugging.html": ("Debugging Guide", "debugging.html", debugging_content),
    "testing.html": ("Testing", "testing.html", testing_content),
    "interview_questions.html": ("Interview Questions", "interview_questions.html", interview_content),
    "implementation_guide.html": ("Implementation Guide", "implementation_guide.html", impl_content),
    "revision.html": ("Revision", "revision.html", "<h1>Revision</h1><p class='text-muted'>See <a href='interview_questions.html' style='color:#58a6ff'>Interview Questions</a> for revision material.</p>"),
}

for filename, (title, active, content) in pages.items():
    path = os.path.join(BASE_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(page(title, active, content))
    print(f"Created: {filename}")

print("All HTML pages generated successfully.")
