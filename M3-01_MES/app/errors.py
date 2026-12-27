"""统一业务异常与错误码目录。"""
from __future__ import annotations

from typing import Any

from app.config import load_errors

ERRORS = load_errors()


class MesError(Exception):
    def __init__(self, code: str, detail: Any = None, *, message: str | None = None):
        spec = ERRORS.get(code, {"code": code, "http": 500, "category": "SYSTEM", "message": "系统内部错误"})
        self.code = code
        self.http = int(spec["http"])
        self.category = spec["category"]
        self.message = message or spec["message"]
        self.detail = detail
        super().__init__(self.message)

    def to_dict(self, trace_id: str = "") -> dict[str, Any]:
        return {
            "code": self.code,
            "category": self.category,
            "message": self.message,
            "detail": self.detail,
            "trace_id": trace_id,
        }


def raise_if(cond: bool, code: str, detail: Any = None) -> None:
    if cond:
        raise MesError(code, detail)
