"""
Pydantic data models for the LLM-Powered Engineering Log Analyzer.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class EventType(str, Enum):
    BT_DISCONNECT = "BT_DISCONNECT"
    BT_CONNECT_FAIL = "BT_CONNECT_FAIL"
    SCO_FAIL = "SCO_FAIL"
    BLE_FAIL = "BLE_FAIL"
    AUDIO_ROUTING = "AUDIO_ROUTING"
    PANIC = "PANIC"
    COREDUMP = "COREDUMP"
    ASSERTION = "ASSERTION"
    TIMEOUT = "TIMEOUT"
    TEST_FAILURE = "TEST_FAILURE"
    WARNING = "WARNING"
    GENERIC_ERROR = "GENERIC_ERROR"


class AnalysisSource(str, Enum):
    OBSERVED = "OBSERVED"
    RULE_BASED = "RULE_BASED"
    LLM_HYPOTHESIS = "LLM_HYPOTHESIS"


class LogLine(BaseModel):
    line_number: int
    raw_text: str
    timestamp: Optional[datetime] = None
    level: Optional[str] = None
    component: Optional[str] = None
    message: str = ""

    @field_validator("raw_text")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.rstrip()


class FailureEvent(BaseModel):
    event_id: str
    event_type: EventType
    severity: Severity
    component: str
    timestamp: Optional[datetime] = None
    line_number: int
    raw_line: str
    description: str
    observed_evidence: list[str] = Field(default_factory=list)
    analysis_source: AnalysisSource = AnalysisSource.RULE_BASED
    context_lines: list[str] = Field(default_factory=list)


class FailureGroup(BaseModel):
    group_id: str
    group_name: str
    event_ids: list[str]
    primary_event_type: EventType
    severity: Severity
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    event_count: int = 0
    suspected_cause: str
    analysis_source: AnalysisSource = AnalysisSource.RULE_BASED


class LLMAnalysis(BaseModel):
    hypothesis_disclaimer: str = Field(
        default=(
            "The following analysis is AI-generated and represents hypotheses only. "
            "These suggestions require validation by a qualified engineer. "
            "Do not treat LLM output as confirmed root cause."
        )
    )
    provider: str
    model: str
    primary_hypothesis: str
    alternative_hypotheses: list[str] = Field(default_factory=list)
    investigation_steps: list[str] = Field(default_factory=list)
    confidence_note: str = Field(
        default="Confidence cannot be quantified without domain-specific validation."
    )
    raw_llm_response: Optional[str] = None


class IncidentSummary(BaseModel):
    report_id: str
    generated_at: datetime = Field(default_factory=datetime.now)
    source_file: str
    analysis_mode: str

    total_lines_parsed: int = 0
    total_events_found: int = 0
    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0

    events: list[FailureEvent] = Field(default_factory=list)
    groups: list[FailureGroup] = Field(default_factory=list)
    affected_components: list[str] = Field(default_factory=list)

    rule_based_summary: str
    top_failure_patterns: list[str] = Field(default_factory=list)
    immediate_actions: list[str] = Field(default_factory=list)
    llm_analysis: Optional[LLMAnalysis] = None

    @property
    def has_critical(self) -> bool:
        return self.critical_count > 0

    @property
    def has_panic_or_coredump(self) -> bool:
        return any(
            e.event_type in (EventType.PANIC, EventType.COREDUMP)
            for e in self.events
        )
