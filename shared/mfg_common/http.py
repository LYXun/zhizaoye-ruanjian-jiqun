"""FastAPI 横切依赖：请求上下文、鉴权、契约头与幂等校验。"""
from __future__ import annotations

import os
from dataclasses import dataclass

from fastapi import Request

from .auth import Principal, verify_dev_token
from .errors import error
from .tracing import make_traceparent, parse_traceparent

ENV = os.environ.get("MFG_ENV", "dev")


@dataclass
class Context:
    trace_id: str
    request_id: str
    contract_id: str
    contract_version: str
    principal: Principal | None


def context(request: Request) -> Context:
    trace_id, span = parse_traceparent(request.headers.get("traceparent"))
    request_id = request.headers.get("X-Request-Id") or span
    return Context(trace_id, request_id,
                   request.headers.get("X-Contract-Id", ""),
                   request.headers.get("X-Contract-Version", ""),
                   verify_dev_token(request.headers.get("Authorization", "").removeprefix("Bearer ")))


def traceparent_header(ctx: Context) -> str:
    return make_traceparent(ctx.trace_id)


def require_auth(request: Request, permission: str, *, resource_owners: set[str] | None = None,
                 actor_system: str | None = None) -> Context | tuple[int, dict]:
    from .auth import authorize
    ctx = context(request)
    ok, reason = authorize(ctx.principal, permission, resource_owners=resource_owners,
                           actor_system=actor_system, environment=ENV)
    if not ok:
        return error(reason, trace_id=ctx.trace_id, request_id=ctx.request_id, contract_id=ctx.contract_id)
    return ctx


def require_headers(request: Request, *, idempotency: bool = False, contract: bool = False,
                    version: bool = False) -> Context | tuple[int, dict]:
    ctx = context(request)
    errs = []
    if idempotency:
        key = request.headers.get("Idempotency-Key", "")
        if not (8 <= len(key) <= 128):
            errs.append("Idempotency-Key 必填且长度 8~128")
    if contract:
        cid = request.headers.get("X-Contract-Id", "")
        if not (cid.startswith("IF-") and len(cid) == 7 and cid[3:].isdigit()):
            errs.append("X-Contract-Id 必填且符合 IF-NNNN")
    if version and not request.headers.get("X-Contract-Version"):
        errs.append("X-Contract-Version 必填")
    if errs:
        return error("VALIDATION_ERROR", "；".join(errs), trace_id=ctx.trace_id,
                     request_id=ctx.request_id, contract_id=ctx.contract_id)
    return ctx


def guard(request: Request, permission: str | None = None, *, idempotency: bool = False,
          contract: bool = False, version: bool = False, resource_owners: set[str] | None = None,
          actor_system: str | None = None) -> tuple[Context | None, tuple[int, dict] | None]:
    """统一守卫：返回 (ctx, None) 或 (None, error_tuple)。"""
    ctx = context(request)
    if permission:
        from .auth import authorize
        ok, reason = authorize(ctx.principal, permission, resource_owners=resource_owners,
                               actor_system=actor_system, environment=ENV)
        if not ok:
            return None, error(reason, trace_id=ctx.trace_id, request_id=ctx.request_id, contract_id=ctx.contract_id)
    errs = []
    if idempotency and not (8 <= len(request.headers.get("Idempotency-Key", "")) <= 128):
        errs.append("Idempotency-Key 必填且长度 8~128")
    cid = request.headers.get("X-Contract-Id", "")
    if contract and not (cid.startswith("IF-") and len(cid) == 7 and cid[3:].isdigit()):
        errs.append("X-Contract-Id 必填且符合 IF-NNNN")
    if version and not request.headers.get("X-Contract-Version"):
        errs.append("X-Contract-Version 必填")
    if errs:
        return None, error("VALIDATION_ERROR", "；".join(errs), trace_id=ctx.trace_id,
                           request_id=ctx.request_id, contract_id=ctx.contract_id)
    return ctx, None
