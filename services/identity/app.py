"""身份与审计最小可用版（T-005）：dev/test 占位签发、RBAC/ABAC 决策、append-only 审计。"""
from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared"))

from mfg_common.auth import PERMISSIONS, Principal, issue_dev_token, verify_dev_token  # noqa: E402
from mfg_common.errors import envelope, error  # noqa: E402
from mfg_common.http import guard  # noqa: E402
from mfg_common.store import MemoryStore  # noqa: E402

app = FastAPI(title="制造业软件集群 · 身份与审计服务", version="1.0.0",
              description="dev/test 占位 HS256 签发；生产由 OIDC IdP RS256 提供（ADR-0006）")
store = MemoryStore()


def err(t: tuple[int, dict]) -> JSONResponse:
    return JSONResponse(status_code=t[0], content=t[1])


def ok(data, ctx):
    return envelope(data, trace_id=ctx.trace_id, request_id=ctx.request_id)


@app.get("/healthz")
def healthz():
    return {"status": "alive", "service": "identity-service"}


@app.get("/readyz")
def readyz():
    return {"status": "ready", "environment": "dev/test-placeholder"}


@app.post("/v1/auth/token")
def issue_token(request: Request, body: dict):
    ctx, e = guard(request)
    if e:
        return err(e)
    import os
    if os.environ.get("MFG_ENV") == "prod":
        return err(error("FORBIDDEN", "生产禁止使用 dev 占位签发接口，须走 OIDC IdP", trace_id=ctx.trace_id))
    roles = body.get("roles", [])
    if not roles or any(r not in PERMISSIONS for r in roles):
        return err(error("VALIDATION_ERROR", "角色非法或为空", trace_id=ctx.trace_id))
    p = Principal(sub=body.get("sub", "dev-user"), roles=roles,
                  attrs=body.get("attrs", {}), actor_type="SERVICE_DEV")
    token = issue_dev_token(p, int(body.get("ttl_seconds", 3600)))
    store.audit.append(category="AUTHN_AUTHZ", actor_type="SERVICE", actor_id=p.sub,
                       action="ISSUE_DEV_TOKEN", target_type="TOKEN", result="OK",
                       detail={"roles": roles}, trace_id=ctx.trace_id)
    return ok({"access_token": token, "token_type": "Bearer", "expires_in": body.get("ttl_seconds", 3600)}, ctx)


@app.get("/v1/auth/introspect")
def introspect(request: Request):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    p = verify_dev_token(request.headers.get("Authorization", "").removeprefix("Bearer "))
    if not p:
        return err(error("UNAUTHENTICATED", trace_id=ctx.trace_id))
    return ok({"sub": p.sub, "roles": p.roles, "attrs": p.attrs, "exp": p.exp}, ctx)


@app.post("/v1/policies/evaluate")
def evaluate_policy(request: Request, body: dict):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    from mfg_common.auth import authorize
    p = verify_dev_token(body.get("token", "")) or ctx.principal
    allowed, reason = authorize(p, body.get("permission", ""),
                                resource_owners=set(body.get("resource_owners", [])),
                                actor_system=body.get("actor_system"))
    store.audit.append(category="AUTHN_AUTHZ", actor_type="SERVICE", actor_id=(p.sub if p else "anonymous"),
                       action="EVALUATE_POLICY", target_type=body.get("permission"), result=reason,
                       trace_id=ctx.trace_id)
    return ok({"decision": "ALLOW" if allowed else "DENY", "reason": reason}, ctx)


@app.get("/v1/audit/events")
def query_audit(request: Request, category: str | None = None, actor_id: str | None = None,
                result: str | None = None, limit: int = 100):
    ctx, e = guard(request, "AUDIT")
    if e:
        return err(e)
    rows = store.audit.query(category=category, actor_id=actor_id, result=result, limit=min(500, max(1, limit)))
    return ok({"items": rows, "total": len(rows)}, ctx)


@app.get("/v1/audit/export")
def export_audit(request: Request):
    ctx, e = guard(request, "READ_AUDIT")
    if e:
        return err(e)
    store.audit.append(category="AUTHN_AUTHZ", actor_type="USER", actor_id=ctx.principal.sub,
                       action="EXPORT_AUDIT", target_type="AUDIT_LOG", result="OK", trace_id=ctx.trace_id)
    return JSONResponse(content=store.audit.export_jsonl(), media_type="application/x-ndjson",
                        headers={"Content-Disposition": 'attachment; filename="audit-export.jsonl"'})
