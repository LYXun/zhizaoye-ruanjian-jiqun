"""统一错误目录与 Envelope 构造（openapi.yaml ErrorEnvelope）。"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

ERROR_CATALOG = {
    "VALIDATION_ERROR": (400, "请求校验失败"),
    "UNAUTHENTICATED": (401, "未认证或凭据无效"),
    "FORBIDDEN": (403, "权限或主数据主责不足"),
    "NOT_FOUND": (404, "资源不存在"),
    "IDEMPOTENCY_CONFLICT": (409, "幂等键冲突且载荷不一致"),
    "VERSION_CONFLICT": (409, "版本冲突（乐观锁）"),
    "DUPLICATE_BUSINESS_KEY": (409, "业务键重复"),
    "CONTRACT_VERSION_UNSUPPORTED": (409, "契约版本不受支持"),
    "RATE_LIMITED": (429, "超出契约限流"),
    "INTERNAL_ERROR": (500, "内部错误"),
    "DEPENDENCY_UNAVAILABLE": (503, "依赖未就绪"),
}


def envelope(data: Any = None, *, trace_id: str = "", request_id: str = "", contract_id: str = "") -> dict:
    return {
        "code": "OK",
        "message": "ok",
        "data": data,
        "meta": {
            "trace_id": trace_id, "request_id": request_id, "contract_id": contract_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    }


def error(code: str, message: str | None = None, *, details: list | None = None,
          trace_id: str = "", request_id: str = "", contract_id: str = "") -> tuple[int, dict]:
    status, default = ERROR_CATALOG.get(code, (500, "未知错误"))
    body = envelope(None, trace_id=trace_id, request_id=request_id, contract_id=contract_id)
    body.update({"code": code, "message": message or default, "details": details or []})
    return status, body
