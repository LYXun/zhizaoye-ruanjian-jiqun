"""W3C Trace Context 解析与生成（OTel 基线占位，避免强依赖 SDK）。"""
from __future__ import annotations

import re
import uuid

TRACEPARENT = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")


def new_trace_id() -> str:
    return uuid.uuid4().hex


def parse_traceparent(header: str | None) -> tuple[str, str]:
    if header:
        m = TRACEPARENT.fullmatch(header.strip())
        if m:
            return m.group(1), m.group(2)
    return new_trace_id(), new_trace_id()[:16]


def make_traceparent(trace_id: str, span_id: str | None = None) -> str:
    span = (span_id or uuid.uuid4().hex[:16]).zfill(16)
    return f"00-{trace_id}-{span}-01"
