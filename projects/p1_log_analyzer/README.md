# 🔬 Portfolio Project 1: LLM-Powered Test Log Analyzer

> **AI Engineering Masterclass — Portfolio Project 1**  
> Uses LLMs to analyze test logs and generate structured failure reports with root cause analysis and fix suggestions.

---

## What This Project Demonstrates

| Skill | How It's Demonstrated |
|-------|----------------------|
| **LLM API Integration** | Gemini + Groq with provider abstraction pattern |
| **Structured Output** | Pydantic v2 models for LLM JSON responses |
| **Prompt Engineering** | System prompt engineering for consistent structured output |
| **Error Handling** | Retry logic, JSON cleaning, fallback strategies |
| **Python Engineering** | Type hints, docstrings, argparse CLI, exit codes |
| **Testing** | 20+ pytest tests with mocks, unit + integration split |
| **SDET Background** | Directly relevant to test failure analysis domain |

## Architecture

```
Input: Log file or text
       ↓
chunk_log()           # Handle large files, prioritize errors
       ↓
LogAnalyzer.analyze() # LLM call with retry + JSON cleaning
       ↓
FailureReport (Pydantic) # Structured, validated output
       ↓
format_report_terminal() | save_report_json() | save_report_html()
```

## Quick Start

```bash
# Install dependencies
cd projects/p1_log_analyzer
uv sync

# Activate environment
source .venv/bin/activate

# Analyze a log file
python src/log_analyzer.py --file sample_data/sample_error.log

# Analyze with Groq (faster)
python src/log_analyzer.py --file sample_data/sample_error.log --provider groq

# Analyze text directly
python src/log_analyzer.py --text "ERROR: NullPointerException at DatabaseManager.connect() line 42"

# Save reports
python src/log_analyzer.py --file sample_data/sample_error.log \
  --output-json report.json \
  --output-html report.html
```

## Running Tests

```bash
# Unit tests only (no API calls, fast)
uv run pytest tests/ -v -m "not integration"

# Integration tests (requires real API keys)
uv run pytest tests/ -v -m integration

# All tests with coverage
uv run pytest tests/ -v --tb=short

# Expected: 20 unit tests PASS in < 2 seconds
```

## Project Structure

```
p1_log_analyzer/
├── src/
│   └── log_analyzer.py       # Main analyzer module
├── tests/
│   └── test_log_analyzer.py  # 20+ pytest tests
├── sample_data/
│   ├── sample_error.log      # Python pytest failure log
│   ├── sample_crash.log      # System crash dump
│   └── expected_output.json  # Expected analysis result
├── pyproject.toml
├── .env.example
└── README.md
```

## Key Engineering Decisions

**Why temperature=0?**  
Structured JSON output extraction is a classification task, not a creative one. Temperature=0 makes the model deterministic and consistent — critical for a tool used in CI/CD pipelines where reliability matters.

**Why retry with JSON cleaning?**  
LLMs occasionally return valid JSON wrapped in markdown code fences or with surrounding text. The `_clean_json_response()` method handles these cases before attempting JSON parsing. Three retries with an explicit reminder prompt catch most formatting issues.

**Why Pydantic for output validation?**  
Pydantic v2 validates that every required field is present and correctly typed before the report is used. If the LLM returns `total_errors: "two"` instead of `total_errors: 2`, Pydantic catches it immediately rather than causing a confusing error later.

**Why a fallback report?**  
The system degrades gracefully: if all JSON parsing attempts fail, it returns a minimal report with the error count from simple string matching. The user gets some output even in the worst case.

## Interview Talking Points

- "Applied my SDET background directly — this tool automates failure triage I previously did manually"
- "Used structured outputs with Pydantic to ensure the LLM returns machine-readable reports with schema validation"
- "Implemented exponential backoff retry and JSON cleaning for production robustness"
- "Separated unit tests (mocked LLM) from integration tests to enable fast CI feedback"
- "Exit code 1 on critical errors makes this usable in CI/CD pipelines"

## Sample Output

```
═════════════════════════════════════════════════════════════════
  LLM-POWERED LOG ANALYSIS REPORT
  Source: test_results.log
═════════════════════════════════════════════════════════════════

📋 SUMMARY
  2 critical failures in Bluetooth pairing module. All failures
  related to timeout in async pairing flow.

  Total Errors:    2
  Critical Errors: 0

🚨 ERRORS FOUND (2)
  🟠 [HIGH] Error 1: TimeoutError
     Component:  bluetooth_manager
     Line:       112
     Message:    Device pairing timed out after 30s

🔍 ROOT CAUSE
  Bluetooth pairing state machine not reaching PAIRED state before
  assertion; async pairing flow does not properly await completion.

🔧 SUGGESTED FIXES
  1. Increase pairing timeout from 30s to 60s for test environment
  2. Add explicit polling wait for PAIRED state
  3. Review async flow in bluetooth_manager.py:100-120
