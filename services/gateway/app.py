"""统一网关最小可用版（T-005 / T-007）：实现 contracts/openapi.yaml 机制层路径。"""
from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared"))

from mfg_common.contract_validator import ContractRegistry  # noqa: E402
from mfg_common.errors import envelope, error  # noqa: E402
from mfg_common.http import guard, traceparent_header  # noqa: E402
from mfg_common.idempotency import IdempotencyStore  # noqa: E402
from mfg_common.store import MemoryStore  # noqa: E402

app = FastAPI(title="制造业软件集群 · 统一网关", version="1.0.0",
              description="参考实现：OpenAPI 3.1 机制层契约；无真实业务凭据")
store = MemoryStore()
registry = ContractRegistry()
idem = IdempotencyStore()


def err(t: tuple[int, dict]) -> JSONResponse:
    return JSONResponse(status_code=t[0], content=t[1])


def ok(data, ctx):
    return envelope(data, trace_id=ctx.trace_id, request_id=ctx.request_id, contract_id=ctx.contract_id)


def check_contract(ctx, from_system: str | None = None, to_system: str | None = None):
    if not ctx.contract_id:
        return error("VALIDATION_ERROR", "缺少 X-Contract-Id 契约头", trace_id=ctx.trace_id)
    errs = registry.validate_contract_id(ctx.contract_id, from_system, to_system)
    if errs:
        return error("CONTRACT_VERSION_UNSUPPORTED", "；".join(errs), trace_id=ctx.trace_id)
    return None


@app.get("/healthz")
def healthz():
    return {"status": "alive", "service": "api-gateway"}


@app.get("/readyz")
def readyz():
    ready = bool(store.systems) and len(registry.contracts) == 805
    return JSONResponse(status_code=200 if ready else 503,
                        content={"status": "ready" if ready else "degraded",
                                 "systems": len(store.systems), "contracts": len(registry.contracts)})


@app.get("/v1/systems")
def list_systems(request: Request, page: int = 1, page_size: int = 20,
                 category: str | None = None, layer: str | None = None, priority: str | None = None):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    rows = list(store.systems.values())
    if category:
        rows = [r for r in rows if r["category_code"] == category]
    if layer:
        rows = [r for r in rows if r["layer_code"] == layer]
    if priority:
        rows = [r for r in rows if r["priority"] == priority]
    page = max(1, page)
    page_size = min(200, max(1, page_size))
    start = (page - 1) * page_size
    return ok({"items": rows[start:start + page_size], "total": len(rows), "page": page,
               "page_size": page_size, "has_next": start + page_size < len(rows)}, ctx)


@app.get("/v1/systems/{system_id}")
def get_system(system_id: str, request: Request):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    import re
    if not re.fullmatch(r"M(1[0-2]|[1-9])-\d{2}", system_id):
        return err(error("VALIDATION_ERROR", "系统编号格式非法", trace_id=ctx.trace_id))
    r = store.systems.get(system_id)
    if not r:
        return err(error("NOT_FOUND", trace_id=ctx.trace_id))
    return ok(r, ctx)


@app.get("/v1/contracts")
def list_contracts(request: Request, page: int = 1, page_size: int = 20,
                   from_system: str | None = None, to_system: str | None = None, status: str | None = None):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    rows = list(store.contracts.values())
    if from_system:
        rows = [r for r in rows if r["from_system"] == from_system]
    if to_system:
        rows = [r for r in rows if r["to_system"] == to_system]
    if status:
        rows = [r for r in rows if r["status"] == status]
    start = (max(1, page) - 1) * min(200, max(1, page_size))
    size = min(200, max(1, page_size))
    return ok({"items": rows[start:start + size], "total": len(rows)}, ctx)


@app.put("/v1/contracts/{contract_id}")
def upsert_contract(contract_id: str, request: Request, body: dict):
    ctx, e = guard(request, "WRITE_CONTRACT", idempotency=True, version=True)
    if e:
        return err(e)
    ce = check_contract(ctx, body.get("from_system"), body.get("to_system"))
    if ce:
        return err(ce)
    missing = registry.validate_checklist(body.get("checklist", {}))
    if missing:
        return err(error("VALIDATION_ERROR", "；".join(missing), trace_id=ctx.trace_id))
    key = request.headers["Idempotency-Key"]
    state = idem.check(key, {"contract_id": contract_id, **body})
    if state == "CONFLICT":
        return err(error("IDEMPOTENCY_CONFLICT", trace_id=ctx.trace_id))
    if state == "REPLAY":
        return ok(idem.result(key), ctx)
    rec = store.contracts.get(contract_id)
    if not rec:
        return err(error("NOT_FOUND", trace_id=ctx.trace_id))
    rec.update({"field_mapping": body.get("field_mapping", {}), "checklist": body["checklist"],
                "status": "REVIEWED", "contract_version": ctx.contract_version})
    resp = {"contract_id": contract_id, "status": rec["status"], "contract_version": rec["contract_version"]}
    idem.complete(key, resp)
    store.audit.append(category="CONTRACT_CHANGE", actor_type="USER",
                       actor_id=ctx.principal.sub if ctx.principal else "anonymous",
                       action="UPSERT_CONTRACT", target_type="IF_CONTRACT", target_id=contract_id,
                       contract_id=contract_id, result="OK", trace_id=ctx.trace_id)
    return ok(resp, ctx)


@app.get("/v1/master-data/{object_name}")
def get_master_data(object_name: str, request: Request, business_key: str | None = None, as_of: str | None = None):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    if object_name not in store.objects:
        return err(error("NOT_FOUND", f"未登记数据对象：{object_name}", trace_id=ctx.trace_id))
    return ok({"object": store.objects[object_name],
               "records": store.get_master_records(object_name, business_key)}, ctx)


@app.post("/v1/master-data/{object_name}", status_code=201)
def create_master_data(object_name: str, request: Request, body: dict):
    obj = store.objects.get(object_name)
    if not obj:
        return err(error("NOT_FOUND", trace_id=context_trace(request)))
    owners = {obj["owner_system"]}
    ctx, e = guard(request, "WRITE_MASTER_DATA", idempotency=True, contract=True,
                   resource_owners=owners, actor_system=body.get("owner_system"))
    if e:
        return err(e)
    ce = check_contract(ctx)
    if ce:
        return err(ce)
    key = request.headers["Idempotency-Key"] + ":" + body["business_key"]
    state = idem.check(key, body)
    if state == "CONFLICT":
        return err(error("IDEMPOTENCY_CONFLICT", trace_id=ctx.trace_id))
    if state == "REPLAY":
        return ok(idem.result(key), ctx)
    rec, status = store.put_master_record(object_name, body["business_key"], body["owner_system"],
                                          body["payload"], body.get("plant_code", "DEFAULT"))
    if status != "OK":
        return err(error(status, trace_id=ctx.trace_id))
    out = {"id": rec["id"], "object_name": object_name, "business_key": rec["business_key"],
           "owner_system": rec["owner_system"], "version": rec["version"]}
    idem.complete(key, out)
    store.audit.append(category="MASTER_DATA", actor_type="USER", actor_id=ctx.principal.sub,
                       action="UPSERT_MASTER_RECORD", target_type=object_name,
                       target_id=rec["business_key"], contract_id=ctx.contract_id,
                       result="OK", trace_id=ctx.trace_id)
    return ok(out, ctx)


def context_trace(request: Request) -> str:
    from mfg_common.http import context
    return context(request).trace_id


@app.post("/v1/work-orders", status_code=201)
def create_work_order(request: Request, body: dict):
    ctx, e = guard(request, "INGEST_EVENT", idempotency=True, contract=True)
    if e:
        return err(e)
    if not body.get("work_order_no") or not body.get("product_code") or body.get("planned_qty") is None:
        return err(error("VALIDATION_ERROR", "缺必填字段", trace_id=ctx.trace_id))
    rec, status = store.create_work_order(body)
    if status != "OK":
        return err(error(status, trace_id=ctx.trace_id))
    store.audit.append(category="INTEGRATION", actor_type="USER", actor_id=ctx.principal.sub,
                       action="CREATE_WORK_ORDER", target_type="WORK_ORDER",
                       target_id=rec["work_order_no"], contract_id=ctx.contract_id,
                       result="OK", trace_id=ctx.trace_id)
    return ok(rec, ctx)


@app.get("/v1/work-orders/{work_order_no}")
def get_work_order(work_order_no: str, request: Request):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    r = store.work_orders.get(work_order_no)
    if not r:
        return err(error("NOT_FOUND", trace_id=ctx.trace_id))
    return ok(r, ctx)


@app.patch("/v1/work-orders/{work_order_no}")
def patch_work_order(work_order_no: str, request: Request, body: dict):
    ctx, e = guard(request, "INGEST_EVENT", idempotency=True)
    if e:
        return err(e)
    r, status = store.patch_work_order(work_order_no, body)
    if status != "OK":
        return err(error(status, trace_id=ctx.trace_id))
    return ok(r, ctx)


@app.get("/v1/batches/{batch_no}/trace")
def get_batch_trace(batch_no: str, request: Request, aspect: str | None = None):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    return ok({"batch_no": batch_no, "aspect": aspect, "events": [], "mode": "offline-skeleton",
               "notice": "追溯事件由 Wave 1 工单/批次状态机写入"}, ctx)


@app.post("/v1/quality-inspections", status_code=201)
def create_inspection(request: Request, body: dict):
    ctx, e = guard(request, "INGEST_EVENT", idempotency=True, contract=True)
    if e:
        return err(e)
    if not {"inspection_no", "batch_no", "result"} <= set(body):
        return err(error("VALIDATION_ERROR", "缺必填字段", trace_id=ctx.trace_id))
    rec, status = store.create_inspection(body)
    if status != "OK":
        return err(error(status, trace_id=ctx.trace_id))
    return ok(rec, ctx)


@app.get("/v1/kpis/{kpi_code}")
def get_kpi(kpi_code: str, request: Request, plant_code: str | None = None,
            period_start: str | None = None, period_end: str | None = None):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    r = store.kpis.get(kpi_code)
    if not r:
        return err(error("NOT_FOUND", trace_id=ctx.trace_id))
    return ok({"definition": r, "facts": [], "notice": "指标口径来自 79 KPI 基线；事实值由 Wave 1 写入"}, ctx)


@app.post("/v1/events", status_code=202)
def ingest_event(request: Request, body: dict):
    ctx, e = guard(request, "INGEST_EVENT", idempotency=True, contract=True)
    if e:
        return err(e)
    errs = registry.validate_cloud_event(body)
    if errs:
        return err(error("VALIDATION_ERROR", "；".join(errs), trace_id=ctx.trace_id))
    rec, status = store.ingest_inbox(ctx.contract_id, request.headers["Idempotency-Key"], body)
    store.audit.append(category="INTEGRATION", actor_type="SERVICE", actor_id=body["source"],
                       action="INGEST_EVENT", target_type="CLOUDEVENT", target_id=body["id"],
                       contract_id=ctx.contract_id, result="ACCEPTED", trace_id=ctx.trace_id)
    return ok({"inbox_id": rec["id"], "status": rec["status"], "replay": status == "REPLAY",
               "traceparent": traceparent_header(ctx)}, ctx)


@app.get("/v1/reconciliations")
def list_reconciliations(request: Request, contract_id: str | None = None, page: int = 1):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    rows = [r for r in store.reconciliations.values() if not contract_id or r["contract_id"] == contract_id]
    return ok({"items": rows, "total": len(rows), "page": max(1, page)}, ctx)
