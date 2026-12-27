"""FastAPI 依赖：鉴权、RBAC 默认 DENY、契约头、幂等键与 trace_id。"""
from __future__ import annotations

import json
from typing import Any

from fastapi import Depends, Request

from app.envelope import new_trace_id
from app.errors import MesError, raise_if
from app.idempotency import fingerprint
from app.security import require_permission, verify_token


def get_db(request: Request):
    return request.app.state.db


def get_settings(request: Request) -> dict[str, Any]:
    return request.app.state.settings


def trace_id(request: Request) -> str:
    return getattr(request.state, "trace_id", "") or new_trace_id()


def auth(request: Request, db=Depends(get_db), settings=Depends(get_settings)) -> dict[str, Any]:
    header = request.headers.get("Authorization", "")
    raise_if(not header.startswith("Bearer "), "AUTH_REQUIRED")
    token = header[7:].strip()
    claims = verify_token(token, settings["security"]["jwt_secret"])
    with db.read() as (_, cur):
        cur.execute(
            "SELECT 1 FROM sessions WHERE jti=%s AND revoked_at IS NULL AND expires_at > now()",
            (claims.get("jti"),),
        )
        raise_if(cur.fetchone() is None, "AUTH_TOKEN_INVALID")
    return claims


def require(permission: str):
    def _dep(claims: dict[str, Any] = Depends(auth)) -> dict[str, Any]:
        require_permission(claims, permission)
        return claims
    return _dep


def contract_guard(request: Request, settings: dict[str, Any]) -> None:
    if not settings["security"]["require_contract_header"]:
        return
    cid = request.headers.get("X-Contract-Id", "")
    raise_if(not cid, "CONTRACT_HEADER_REQUIRED")
    raise_if(cid != settings["security"]["contract_id"], "CONTRACT_MISMATCH",
             {"expected": settings["security"]["contract_id"], "actual": cid})


def write_guard(request: Request, body: Any, claims: dict[str, Any],
                settings: dict[str, Any]) -> tuple[str, str, str]:
    """校验写契约并返回 (idempotency_key, fingerprint, trace_id)。"""
    contract_guard(request, settings)
    key = request.headers.get("Idempotency-Key", "")
    raise_if(not (8 <= len(key) <= 128), "IDEMPOTENCY_KEY_REQUIRED")
    tid = trace_id(request)
    fp = fingerprint(request.method, request.url.path, body, claims["sub"])
    return key, fp, tid


def body_json(raw: bytes) -> dict[str, Any]:
    if not raw:
        return {}
    try:
        obj = json.loads(raw)
    except Exception as exc:  # noqa: BLE001
        raise MesError("VALIDATION_ERROR", "请求体不是合法 JSON") from exc
    raise_if(not isinstance(obj, dict), "VALIDATION_ERROR", "请求体必须是 JSON 对象")
    return obj


async def handle_write(request: Request, claims: dict[str, Any], permission: str,
                       settings: dict[str, Any], fn) -> dict[str, Any]:
    """统一写入口：RBAC → 契约头/幂等键 → 指纹 → 领域事务 → envelope。"""
    from app.envelope import ok
    body = body_json(await request.body())
    require_permission(claims, permission)
    key, fp, tid = write_guard(request, body, claims, settings)
    result = fn(body, claims["sub"], tid, key, fp, settings["security"]["contract_id"])
    return ok(result, tid)
