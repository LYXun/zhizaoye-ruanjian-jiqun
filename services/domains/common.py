"""12 业务域模块化服务组 · 统一应用工厂（ADR-0009 / v2.0）。

所有域服务共享同一套横切守卫（默认 DENY、契约头、幂等键、乐观锁、append-only 审计），
业务资源与状态机由 db/data_model.yaml 单一事实源派生，禁止手改域 app.py。
"""
from __future__ import annotations

import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared"))

from mfg_common.audit import AuditLog  # noqa: E402
from mfg_common.errors import envelope, error  # noqa: E402
from mfg_common.http import guard  # noqa: E402
from mfg_common.idempotency import IdempotencyStore  # noqa: E402


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _err(t: tuple[int, dict]) -> JSONResponse:
    return JSONResponse(status_code=t[0], content=t[1])


def _ok(data, ctx):
    return envelope(data, trace_id=ctx.trace_id, request_id=ctx.request_id, contract_id=ctx.contract_id)


def _check_value(cname: str, cdef: dict, value):
    if value is None:
        return None
    typ = cdef["type"]
    if "INTEGER" in typ or "BIGINT" in typ:
        if isinstance(value, bool) or not isinstance(value, int):
            return f"{cname} 必须为整数"
    elif any(x in typ for x in ("NUMERIC", "DOUBLE PRECISION")):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return f"{cname} 必须为数值"
    elif "TIMESTAMPTZ" in typ or "DATE" in typ:
        if not isinstance(value, str) or len(value) < 8:
            return f"{cname} 必须为 ISO 日期/时间字符串"
    else:
        if not isinstance(value, str):
            return f"{cname} 必须为字符串"
    return None


def make_domain_app(spec: dict) -> FastAPI:
    """按域规格生成可运行 FastAPI 应用。"""
    code = spec["code"]
    app = FastAPI(title=f"制造业软件集群 · {code} {spec['name']}", version="2.0.0",
                  description="v2.0 12 域模块化服务组（由 db/data_model.yaml 派生，ADR-0009）")
    app.state.spec = spec
    audit_log = AuditLog()
    idem = IdempotencyStore()
    app.state.audit = audit_log
    resources = {r["name"]: r for r in spec["resources"]}
    records: dict[str, dict[str, dict]] = {r["name"]: {} for r in spec["resources"]}
    app.state.records = records

    def audit(ctx, action: str, target_type: str, target_id: str, result: str = "OK"):
        audit_log.append(category="DOMAIN", actor_type="USER",
                         actor_id=ctx.principal.sub if ctx.principal else "anonymous",
                         action=action, target_type=target_type, target_id=target_id,
                         contract_id=ctx.contract_id, result=result, trace_id=ctx.trace_id)

    @app.get("/healthz")
    def healthz():
        return {"status": "alive", "service": f"domain-{code.lower()}", "domain": code}

    @app.get("/readyz")
    def readyz():
        return {"status": "ready", "domain": code, "schema": spec["schema"],
                "resources": len(resources), "systems": len(spec["systems"])}

    @app.get("/v1/meta")
    def meta(request: Request):
        ctx, e = guard(request, "READ")
        if e:
            return _err(e)
        return _ok({"code": code, "schema": spec["schema"], "name": spec["name"],
                    "port": spec["port"], "owner_role": spec["owner_role"],
                    "systems": spec["systems"], "tables": spec["tables"],
                    "resources": list(resources.values())}, ctx)

    @app.get("/v1/records")
    def summary(request: Request):
        ctx, e = guard(request, "READ")
        if e:
            return _err(e)
        data = {name: {"count": len(items), "recent": list(items.values())[-3:]}
                for name, items in records.items()}
        return _ok({"domain": code, "resources": data, "audit_count": len(audit_log.query())}, ctx)

    def register(r: dict):
        rname = r["name"]
        key = r["key"]
        cols = {c["name"]: c for c in r["columns"]}
        state_col = r.get("state_col")
        states = r.get("states", [])
        transitions = r.get("transitions", {})

        def list_items(request: Request, status: str | None = None):
            ctx, e = guard(request, "READ")
            if e:
                return _err(e)
            rows = [dict(v) for v in records[rname].values()]
            if status and state_col:
                rows = [x for x in rows if x.get(state_col) == status]
            return _ok({"items": rows, "total": len(rows), "resource": rname,
                        "states": states, "transitions": transitions}, ctx)

        def create_item(request: Request, body: dict):
            ctx, e = guard(request, "INGEST_EVENT", idempotency=True, contract=True)
            if e:
                return _err(e)
            bkey = str(body.get(key, "")).strip()
            if not bkey:
                return _err(error("VALIDATION_ERROR", f"缺必填业务键 {key}", trace_id=ctx.trace_id))
            problems = []
            for cname, cdef in cols.items():
                v = body.get(cname)
                if cdef["required"] and (v is None or v == ""):
                    problems.append(f"缺必填字段 {cname}")
                elif (msg := _check_value(cname, cdef, v)):
                    problems.append(msg)
            if problems:
                return _err(error("VALIDATION_ERROR", "；".join(problems), trace_id=ctx.trace_id))
            idem_key = request.headers["Idempotency-Key"] + f":create:{rname}:{bkey}"
            state = idem.check(idem_key, body)
            if state == "CONFLICT":
                return _err(error("IDEMPOTENCY_CONFLICT", trace_id=ctx.trace_id))
            if state == "REPLAY":
                return _ok(idem.result(idem_key), ctx)
            if bkey in records[rname]:
                return _err(error("DUPLICATE_BUSINESS_KEY", f"{rname} 已存在 {key}={bkey}", trace_id=ctx.trace_id))
            rec = {cname: body.get(cname) for cname in cols}
            if state_col and states:
                rec[state_col] = body.get(state_col) or states[0]
                if rec[state_col] not in states:
                    return _err(error("VALIDATION_ERROR", f"{state_col} 必须是 {states} 之一", trace_id=ctx.trace_id))
            rec.update({"id": uuid.uuid4().hex, "plant_code": body.get("plant_code", "DEFAULT"),
                        "created_at": _now(), "updated_at": _now(), "created_by":
                        ctx.principal.sub if ctx.principal else "anonymous", "version": 1,
                        "trace_id": ctx.trace_id, key: bkey})
            records[rname][bkey] = rec
            idem.complete(idem_key, rec)
            audit(ctx, "CREATE_" + rname.upper(), rname.upper(), bkey)
            return _ok(rec, ctx)

        def get_item(bkey: str, request: Request):
            ctx, e = guard(request, "READ")
            if e:
                return _err(e)
            rec = records[rname].get(bkey)
            if not rec:
                return _err(error("NOT_FOUND", f"{rname} 不存在 {key}={bkey}", trace_id=ctx.trace_id))
            return _ok(rec, ctx)

        def transition(bkey: str, request: Request, body: dict):
            ctx, e = guard(request, "INGEST_EVENT", idempotency=True, contract=True)
            if e:
                return _err(e)
            rec = records[rname].get(bkey)
            if not rec:
                return _err(error("NOT_FOUND", trace_id=ctx.trace_id))
            if not state_col:
                return _err(error("VALIDATION_ERROR", f"{rname} 无状态机", trace_id=ctx.trace_id))
            target = str(body.get("status", "")).upper()
            current = rec[state_col]
            if target not in transitions.get(current, []):
                return _err(error("VALIDATION_ERROR",
                                  f"非法状态跃迁 {current} → {target or '<空>'}；允许目标：{transitions.get(current, [])}",
                                  trace_id=ctx.trace_id))
            if "version" in body and body["version"] != rec["version"]:
                return _err(error("VERSION_CONFLICT", trace_id=ctx.trace_id))
            idem_key = request.headers["Idempotency-Key"] + f":transition:{rname}:{bkey}:{target}"
            state = idem.check(idem_key, {"bkey": bkey, "target": target, "version": rec["version"]})
            if state == "CONFLICT":
                return _err(error("IDEMPOTENCY_CONFLICT", trace_id=ctx.trace_id))
            if state == "REPLAY":
                return _ok(idem.result(idem_key), ctx)
            rec[state_col] = target
            rec["version"] += 1
            rec["updated_at"] = _now()
            out = {key: bkey, state_col: target, "version": rec["version"], "updated_at": rec["updated_at"]}
            idem.complete(idem_key, out)
            audit(ctx, "TRANSITION_" + rname.upper(), rname.upper(), bkey)
            return _ok(out, ctx)

        app.add_api_route(f"/v1/{rname}", list_items, methods=["GET"], name=f"list_{rname}")
        app.add_api_route(f"/v1/{rname}", create_item, methods=["POST"], status_code=201, name=f"create_{rname}")
        app.add_api_route(f"/v1/{rname}/{{bkey}}", get_item, methods=["GET"], name=f"get_{rname}")
        if state_col and states:
            app.add_api_route(f"/v1/{rname}/{{bkey}}/transition", transition, methods=["POST"],
                              name=f"transition_{rname}")

    for r in spec["resources"]:
        register(r)
    return app
