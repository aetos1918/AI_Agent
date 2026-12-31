"""
Log file parser — converts raw text into structured LogLine objects.
Supports multiple timestamp formats found in real engineering logs.
"""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Generator

from .models import LogLine

_TS_PATTERNS: list[tuple[re.Pattern, str]] = [
    (
        re.compile(
            r"^(?P<ts>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}\.\d+)"
            r"\s+(?P<level>[DIWEF])\s+(?P<component>\S+)\s*:\s*(?P<msg>.*)"
        ),
        "%Y-%m-%d %H:%M:%S.%f",
    ),
    (
        re.compile(
            r"^(?P<ts>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?)"
            r"\s+(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL|PANIC|FATAL)?"
            r"\s*(?P<component>\[[\w.]+\]|\w+(?:\.\w+)*)?\s*:?\s*(?P<msg>.*)"
        ),
        "%Y-%m-%dT%H:%M:%S.%f",
    ),
    (
        re.compile(
            r"^(?P<ts>[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})"
            r"\s+\S+\s+(?P<component>\S+?)(?:\[\d+\])?:\s*(?P<msg>.*)"
        ),
        "%b %d %H:%M:%S",
    ),
    (
        re.compile(
            r"^(?P<ts>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2},\d+)"
            r"\s+-\s+(?P<component>\S+)\s+-\s+(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL)"
            r"\s+-\s+(?P<msg>.*)"
        ),
        "%Y-%m-%d %H:%M:%S,%f",
    ),
    (
        re.compile(
            r"^\[(?P<ts>\d{2}:\d{2}:\d{2}(?:\.\d+)?)\]"
            r"\s+(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL|PANIC|ASSERT)?"
            r"\s*:?\s*(?P<msg>.*)"
        ),
        "%H:%M:%S.%f",
    ),
    (
        re.compile(
            r"^(?:(?P<ts>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}(?:\.\d+)?)\s+)?"
            r"(?P<level>DEBUG|INFO|WARNING|ERROR|CRITICAL|PANIC|ASSERT|FATAL)\s*:\s*(?P<msg>.*)"
        ),
        "%Y-%m-%d %H:%M:%S.%f",
    ),
]

_LEVEL_MAP = {"D": "DEBUG", "I": "INFO", "W": "WARNING", "E": "ERROR", "F": "FATAL"}


def _parse_timestamp(ts_str: str, fmt: str) -> datetime | None:
    ts_str = ts_str.strip().replace(",", ".")
    ts_str = re.sub(r"Z$|[+-]\d{2}:\d{2}$", "", ts_str)
    try:
        return datetime.strptime(ts_str, fmt)
    except (ValueError, OverflowError):
        try:
            base_fmt = fmt.replace(".%f", "").replace(",%f", "")
            ts_no_ms = re.sub(r"\.\d+$", "", ts_str)
            return datetime.strptime(ts_no_ms, base_fmt)
        except (ValueError, OverflowError):
            return None


def _parse_line(line_number: int, raw: str) -> LogLine:
    for pattern, ts_fmt in _TS_PATTERNS:
        m = pattern.match(raw)
        if m:
            groups = m.groupdict()
            ts = _parse_timestamp(groups.get("ts", ""), ts_fmt) if groups.get("ts") else None
            level_raw = groups.get("level") or ""
            level = _LEVEL_MAP.get(level_raw, level_raw.upper()) if level_raw else None
            component = groups.get("component") or None
            msg = groups.get("msg") or raw
            return LogLine(
                line_number=line_number,
                raw_text=raw,
                timestamp=ts,
                level=level,
                component=component,
                message=msg.strip(),
            )
    return LogLine(line_number=line_number, raw_text=raw, message=raw.strip())


def parse_lines(text: str) -> list[LogLine]:
    result: list[LogLine] = []
    for i, raw in enumerate(text.splitlines(), start=1):
        if raw.strip():
            result.append(_parse_line(i, raw))
    return result


def parse_file(path: str | Path) -> list[LogLine]:
    p = Path(path)
    text = p.read_text(encoding="utf-8", errors="replace")
    return parse_lines(text)


def parse_lines_generator(text: str) -> Generator[LogLine, None, None]:
    for i, raw in enumerate(text.splitlines(), start=1):
        if raw.strip():
            yield _parse_line(i, raw)
