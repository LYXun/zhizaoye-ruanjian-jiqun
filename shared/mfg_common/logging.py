"""结构化日志与脱敏过滤器（06 节日志规范）。"""
from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from typing import Any

MASK = re.compile(r"(password|passwd|secret|token|api[_-]?key)\s*[:=]\s*([^,\s\"']+)", re.I)
PHONE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
SENSITIVE_FIELDS = {"password", "passwd", "secret", "token", "api_key", "authorization", "private_key"}


def mask_text(text: str) -> str:
    text = MASK.sub(lambda m: f"{m.group(1)}=<MASKED>", text)
    text = PHONE.sub("<MASKED_PHONE>", text)
    text = EMAIL.sub("<MASKED_EMAIL>", text)
    text = IPV4.sub("<MASKED_IP>", text)
    return text


def mask_dict(data: Any) -> Any:
    if isinstance(data, dict):
        return {k: ("<MASKED>" if k.lower() in SENSITIVE_FIELDS else mask_dict(v)) for k, v in data.items()}
    if isinstance(data, list):
        return [mask_dict(x) for x in data]
    if isinstance(data, str):
        return mask_text(data)
    return data


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": mask_text(record.getMessage()),
            "trace_id": getattr(record, "trace_id", None),
            "request_id": getattr(record, "request_id", None),
        }
        if record.exc_info:
            payload["exception"] = mask_text(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def get_logger(name: str, level: str = "INFO") -> logging.Logger:
    lg = logging.getLogger(name)
    if not lg.handlers:
        h = logging.StreamHandler()
        h.setFormatter(JsonFormatter())
        lg.addHandler(h)
    lg.setLevel(getattr(logging, level.upper(), logging.INFO))
    lg.propagate = False
    return lg
