"""
Observability: structured logging, request metrics, tracing.

Production observability stack:
  - Structured JSON logging with request_id correlation
  - In-memory metrics collector (replace with Prometheus in production)
  - OpenTelemetry-compatible trace context (via structlog/contextvars)
  - Request timing middleware
  - Cost and latency measurement

Design: observability is cross-cutting — injected as middleware, not into business logic.
"""

from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict
from contextvars import ContextVar
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

# Context variable for request correlation
_request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")
_request_start_ctx: ContextVar[float] = ContextVar("request_start", default=0.0)


def get_request_id() -> str:
    return _request_id_ctx.get() or str(uuid.uuid4())[:8]


def set_request_id(request_id: str) -> None:
    _request_id_ctx.set(request_id)


# ---------------------------------------------------------------------------
# Structured logger
# ---------------------------------------------------------------------------


class StructuredLogger:
    """Wraps stdlib logger with structured field injection."""

    def __init__(self, name: str) -> None:
        self._log = logging.getLogger(name)

    def _fmt(self, msg: str, **fields: Any) -> str:
        field_str = " ".join(f"{k}={v!r}" for k, v in fields.items())
        req_id = get_request_id()
        if req_id:
            return f"[{req_id}] {msg} {field_str}".strip()
        return f"{msg} {field_str}".strip()

    def info(self, msg: str, **fields: Any) -> None:
        self._log.info(self._fmt(msg, **fields))

    def warning(self, msg: str, **fields: Any) -> None:
        self._log.warning(self._fmt(msg, **fields))

    def error(self, msg: str, **fields: Any) -> None:
        self._log.error(self._fmt(msg, **fields))

    def debug(self, msg: str, **fields: Any) -> None:
        self._log.debug(self._fmt(msg, **fields))


# ---------------------------------------------------------------------------
# Metrics collector
# ---------------------------------------------------------------------------


class MetricsCollector:
    """In-memory metrics collector.

    In production: replace with Prometheus Counter/Histogram or OpenTelemetry Meter.
    The interface is compatible — swap the implementation without touching callers.
    """

    def __init__(self) -> None:
        self._start_time = time.monotonic()
        self._request_count: int = 0
        self._error_count: int = 0
        self._endpoint_counts: dict[str, int] = defaultdict(int)
        self._total_latency_ms: float = 0.0
        self._doc_count: int = 0
        self._index_size: int = 0
        self._cost_usd: float = 0.0
        self._llm_calls: int = 0

    # -- Request tracking --

    def record_request(self, endpoint: str, latency_ms: float, error: bool = False) -> None:
        self._request_count += 1
        self._endpoint_counts[endpoint] += 1
        self._total_latency_ms += latency_ms
        if error:
            self._error_count += 1

    # -- Business metrics --

    def set_doc_count(self, count: int) -> None:
        self._doc_count = count

    def set_index_size(self, size: int) -> None:
        self._index_size = size

    def record_llm_call(self, provider: str, tokens: int = 0, cost_usd: float = 0.0) -> None:
        self._llm_calls += 1
        self._cost_usd += cost_usd
        logger.debug("LLM call: provider=%s tokens=%d cost=$%.4f", provider, tokens, cost_usd)

    # -- Snapshot --

    def snapshot(self) -> dict[str, Any]:
        uptime = time.monotonic() - self._start_time
        avg_lat = (
            self._total_latency_ms / self._request_count
            if self._request_count > 0
            else 0.0
        )
        return {
            "uptime_seconds": round(uptime, 1),
            "total_requests": self._request_count,
            "error_count": self._error_count,
            "requests_by_endpoint": dict(self._endpoint_counts),
            "avg_response_time_ms": round(avg_lat, 2),
            "documents_indexed": self._doc_count,
            "index_size": self._index_size,
            "llm_calls": self._llm_calls,
            "total_cost_usd": round(self._cost_usd, 6),
        }


# ---------------------------------------------------------------------------
# Cost and latency tracker
# ---------------------------------------------------------------------------


class CostTracker:
    """Track LLM API costs by provider.

    Cost estimates (as of 2024, may change):
      Gemini Flash:   $0.075/1M input tokens, $0.30/1M output tokens
      Groq Llama:    Free tier (rate limited)
      OpenAI GPT-4o: $5/1M input, $15/1M output
      MOCK:          $0
    """

    COST_PER_1K_TOKENS = {
        "mock": 0.0,
        "gemini": 0.0001,    # Gemini Flash input (approximate)
        "groq": 0.0,          # Free tier
        "openai": 0.005,      # GPT-4o input (approximate)
    }

    def __init__(self) -> None:
        self._calls: list[dict[str, Any]] = []

    def record(self, provider: str, input_tokens: int, output_tokens: int) -> float:
        cost_per_1k = self.COST_PER_1K_TOKENS.get(provider.lower(), 0.0)
        cost = (input_tokens + output_tokens) / 1000 * cost_per_1k
        self._calls.append({
            "provider": provider, "input_tokens": input_tokens,
            "output_tokens": output_tokens, "cost_usd": cost,
            "timestamp": datetime.utcnow().isoformat(),
        })
        return cost

    def total_cost(self) -> float:
        return sum(c["cost_usd"] for c in self._calls)

    def summary(self) -> dict[str, Any]:
        by_provider: dict[str, dict[str, Any]] = {}
        for call in self._calls:
            p = call["provider"]
            if p not in by_provider:
                by_provider[p] = {"calls": 0, "total_tokens": 0, "total_cost_usd": 0.0}
            by_provider[p]["calls"] += 1
            by_provider[p]["total_tokens"] += call["input_tokens"] + call["output_tokens"]
            by_provider[p]["total_cost_usd"] += call["cost_usd"]
        return {
            "total_calls": len(self._calls),
            "total_cost_usd": round(self.total_cost(), 6),
            "by_provider": by_provider,
        }


# ---------------------------------------------------------------------------
# Latency timer
# ---------------------------------------------------------------------------


class LatencyTimer:
    """Context manager for measuring latency."""

    def __init__(self, operation: str = "") -> None:
        self.operation = operation
        self.elapsed_ms = 0.0
        self._start = 0.0

    def __enter__(self) -> "LatencyTimer":
        self._start = time.monotonic()
        return self

    def __exit__(self, *args: Any) -> None:
        self.elapsed_ms = (time.monotonic() - self._start) * 1000
        if self.operation:
            logger.debug("%s completed in %.1fms", self.operation, self.elapsed_ms)


# ---------------------------------------------------------------------------
# Singletons
# ---------------------------------------------------------------------------

# Global instances — created once and shared across the application
metrics = MetricsCollector()
cost_tracker = CostTracker()
slogger = StructuredLogger("platform")
