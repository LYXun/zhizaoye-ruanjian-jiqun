"""统一响应 envelope：status / data / trace_id / errors。"""
from __future__ import annotations

import uuid
from typing import Any

from fastapi.responses import JSONResponse

from app.errors import MesError


def new_trace_id() -> str:
    return uuid.uuid4().hex


def ok(data: Any, trace_id: str = "", *, status_code: int = 200) -> dict[str, Any]:
    return {"status": "ok", "data": data, "trace_id": trace_id, "errors": []}


def fail(error: MesError | dict[str, Any], trace_id: str = "") -> JSONResponse:
    if isinstance(error, MesError):
        payload = error.to_dict(trace_id)
        code = error.http
    else:
        payload = {
            "code": error.get("code", "INTERNAL_ERROR"),
            "category": error.get("category", "SYSTEM"),
            "message": error.get("message", "系统内部错误"),
            "detail": error.get("detail"),
            "trace_id": trace_id,
        }
        code = int(error.get("http", 500))
    return JSONResponse(
        status_code=code,
        content={"status": "error", "data": None, "trace_id": trace_id, "errors": [payload]},
    )


def paginate(items: list[Any], total: int, page: int, page_size: int, trace_id: str = "") -> dict[str, Any]:
    return ok({
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": (total + page_size - 1) // page_size if page_size else 0,
    }, trace_id)
