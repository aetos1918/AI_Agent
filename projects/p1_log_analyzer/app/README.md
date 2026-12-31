# LLM-Powered Log Analyzer — App

Part of the **AI Engineering Masterclass** — Portfolio Project P1.

Analyzes automation test logs (BT disconnect storms, panic/coredump sequences) using pattern recognition and optional LLM analysis. Works fully offline with deterministic output.

## Quick Start (Offline)

```bash
cd projects/p1_log_analyzer/app

# Install dependencies
uv pip install pydantic pytest

# Analyze a sample log file
python -m log_analyzer.cli data/bt_disconnect_storm.log

# Run offline analysis (no API key)
python -m log_analyzer.cli data/panic_coredump.log --mode offline

# Run tests
python -m pytest tests/ -v
```

## Source Structure

```
app/
├── src/log_analyzer/
│   ├── __init__.py      # Package exports
│   ├── models.py        # Pydantic models (LogEntry, FailureGroup, Report)
│   ├── parser.py        # Log parsing (timestamp, severity, message)
│   ├── classifier.py    # Pattern classification (BT_DISCONNECT, PANIC, etc.)
│   ├── grouper.py       # Group related failures by time + type
│   ├── offline_analyzer.py  # Rule-based analysis (no LLM)
│   ├── llm_analyzer.py  # Optional LLM analysis (requires API key)
│   ├── reporter.py      # Report generation
│   └── cli.py           # Command-line interface
├── tests/
│   ├── conftest.py          # Shared fixtures
│   ├── test_parser.py       # Parser unit tests
│   ├── test_classifier.py   # Classifier unit tests
│   └── test_offline_analyzer.py  # Full offline pipeline tests
├── data/
│   ├── bt_disconnect_storm.log  # Sample BT disconnect log
│   └── panic_coredump.log       # Sample panic/coredump log
└── pyproject.toml
```

## Running Tests

```bash
uv pip install pytest
python -m pytest tests/ -v
python -m pytest tests/ --cov=log_analyzer
```

## Learning Resources

This project is part of the AI Engineering Masterclass. The full educational workbook:
`projects/p1_log_analyzer/README.html`

Includes: Architecture docs, guided labs, debugging guide, interview questions.
