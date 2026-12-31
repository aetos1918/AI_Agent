"""
LLM-Powered Engineering Log Analyzer
AI Engineering Masterclass — Portfolio Project P1

Package structure:
    models.py        — Pydantic data models
    parser.py        — Log line parser (multiple timestamp formats)
    classifier.py    — Rule-based failure event classifier
    grouper.py       — Failure event grouper
    offline_analyzer.py — Full offline analysis pipeline
    llm_analyzer.py  — Optional LLM enrichment layer
    reporter.py      — JSON, HTML, terminal report generators
    cli.py           — Command-line interface
"""
from .models import IncidentSummary, FailureEvent, EventType, Severity
from .offline_analyzer import analyze_text, analyze_file
from .llm_analyzer import enrich_with_llm

__version__ = "1.0.0"
__all__ = [
    "analyze_text",
    "analyze_file",
    "enrich_with_llm",
    "IncidentSummary",
    "FailureEvent",
    "EventType",
    "Severity",
]
