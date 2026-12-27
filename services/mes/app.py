"""M3-01 制造执行系统 · 工单/批次状态机与追溯链最小可用版（WBS T-102 / CH-06）。

遵循 ADR-0006/0007：默认 DENY、幂等键、契约头、乐观锁版本、append-only 审计；
错误目录与响应 envelope 与统一网关同源（shared/mfg_common）。
"""
from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared"))

from mfg_common.errors import envelope, error  # noqa: E402
from mfg_common.http import guard  # noqa: E402
from mfg_common.idempotency import IdempotencyStore  # noqa: E402
from mfg_common.store import MemoryStore  # noqa: E402

app = FastAPI(title="制造业软件集群 · M3-01 MES 工单与追溯", version="1.0.0",
              description="WBS T-102：工单状态机、工序报工与批次正反向追溯（离线参考实现）")
store = MemoryStore()
idem = IdempotencyStore()

TRANSITIONS: dict[str, set[str]] = {
    "CREATED": {"RELEASED", "CANCELLED"},
    "RELEASED": {"IN_PROGRESS", "CANCELLED"},
    "IN_PROGRESS": {"COMPLETED", "CANCELLED"},
    "COMPLETED": {"CLOSED"},
    "CLOSED": set(),
    "CANCELLED": set(),
}


def err(t: tuple[int, dict]) -> JSONResponse:
    return JSONResponse(status_code=t[0], content=t[1])


def ok(data, ctx):
    return envelope(data, trace_id=ctx.trace_id, request_id=ctx.request_id, contract_id=ctx.contract_id)


def write_guard(request: Request):
    return guard(request, "INGEST_EVENT", idempotency=True, contract=True)


def audit(ctx, action: str, target_id: str, result: str = "OK"):
    store.audit.append(category="INTEGRATION", actor_type="USER",
                       actor_id=ctx.principal.sub if ctx.principal else "anonymous",
                       action=action, target_type="WORK_ORDER", target_id=target_id,
                       contract_id=ctx.contract_id, result=result, trace_id=ctx.trace_id)


@app.get("/healthz")
def healthz():
    return {"status": "alive", "service": "mes-work-order"}


@app.get("/readyz")
def readyz():
    return {"status": "ready", "service": "M3-01", "transitions": len(TRANSITIONS)}


@app.get("/v1/work-orders")
def list_work_orders(request: Request, status: str | None = None):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    rows = [dict(r) for r in store.work_orders.values() if not status or r["status"] == status]
    return ok({"items": rows, "total": len(rows), "transitions": {k: sorted(v) for k, v in TRANSITIONS.items()}}, ctx)


@app.post("/v1/work-orders", status_code=201)
def create_work_order(request: Request, body: dict):
    ctx, e = write_guard(request)
    if e:
        return err(e)
    no = str(body.get("work_order_no", "")).strip()
    if not no or not body.get("product_code") or body.get("planned_qty") is None:
        return err(error("VALIDATION_ERROR", "缺必填字段 work_order_no / product_code / planned_qty",
                         trace_id=ctx.trace_id))
    if not isinstance(body["planned_qty"], int) or body["planned_qty"] <= 0:
        return err(error("VALIDATION_ERROR", "planned_qty 必须为正整数", trace_id=ctx.trace_id))
    key = request.headers["Idempotency-Key"] + ":create:" + no
    state = idem.check(key, body)
    if state == "CONFLICT":
        return err(error("IDEMPOTENCY_CONFLICT", trace_id=ctx.trace_id))
    if state == "REPLAY":
        return ok(idem.result(key), ctx)
    rec, status = store.create_work_order({**body, "work_order_no": no,
                                           "material_batches": body.get("material_batches", []),
                                           "reports": []})
    if status != "OK":
        return err(error(status, trace_id=ctx.trace_id))
    idem.complete(key, rec)
    audit(ctx, "CREATE_WORK_ORDER", no)
    return ok(rec, ctx)


@app.get("/v1/work-orders/{no}")
def get_work_order(no: str, request: Request):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    rec = store.work_orders.get(no)
    if not rec:
        return err(error("NOT_FOUND", f"工单不存在：{no}", trace_id=ctx.trace_id))
    return ok(rec, ctx)


@app.post("/v1/work-orders/{no}/transition")
def transition(no: str, request: Request, body: dict):
    ctx, e = write_guard(request)
    if e:
        return err(e)
    rec = store.work_orders.get(no)
    if not rec:
        return err(error("NOT_FOUND", trace_id=ctx.trace_id))
    target = str(body.get("status", "")).upper()
    if target not in TRANSITIONS.get(rec["status"], set()):
        return err(error("VALIDATION_ERROR",
                         f"非法状态跃迁 {rec['status']} → {target or '<空>'}；"
                         f"允许目标：{sorted(TRANSITIONS.get(rec['status'], set()))}",
                         trace_id=ctx.trace_id))
    if "version" in body and body["version"] != rec["version"]:
        return err(error("VERSION_CONFLICT", trace_id=ctx.trace_id))
    key = request.headers["Idempotency-Key"] + ":transition:" + no + ":" + target
    state = idem.check(key, {"no": no, "target": target, "version": rec["version"]})
    if state == "CONFLICT":
        return err(error("IDEMPOTENCY_CONFLICT", trace_id=ctx.trace_id))
    if state == "REPLAY":
        return ok(idem.result(key), ctx)
    rec["status"] = target
    rec["version"] += 1
    rec["updated_at"] = store.now()
    out = {k: rec[k] for k in ("work_order_no", "status", "version", "produced_qty", "planned_qty", "updated_at")}
    idem.complete(key, out)
    audit(ctx, "TRANSITION_WORK_ORDER", no)
    return ok(out, ctx)


@app.post("/v1/work-orders/{no}/report")
def report_progress(no: str, request: Request, body: dict):
    ctx, e = write_guard(request)
    if e:
        return err(e)
    rec = store.work_orders.get(no)
    if not rec:
        return err(error("NOT_FOUND", trace_id=ctx.trace_id))
    if rec["status"] not in ("RELEASED", "IN_PROGRESS"):
        return err(error("VALIDATION_ERROR", f"工单状态 {rec['status']} 不允许报工（需先 RELEASED）",
                         trace_id=ctx.trace_id))
    qty = body.get("qty")
    if not isinstance(qty, int) or qty <= 0:
        return err(error("VALIDATION_ERROR", "qty 必须为正整数", trace_id=ctx.trace_id))
    if rec["produced_qty"] + qty > rec["planned_qty"]:
        return err(error("VALIDATION_ERROR", "累计报工超出计划数量", trace_id=ctx.trace_id))
    key = request.headers["Idempotency-Key"] + ":report:" + no
    state = idem.check(key, body)
    if state == "CONFLICT":
        return err(error("IDEMPOTENCY_CONFLICT", trace_id=ctx.trace_id))
    if state == "REPLAY":
        return ok(idem.result(key), ctx)
    rep = {
        "operation_no": str(body.get("operation_no", "OP10")),
        "qty": qty,
        "batch_no": str(body.get("batch_no", "")),
        "operator": str(body.get("operator", "<待填>")),
        "reported_at": store.now(),
    }
    rec["reports"] = rec.get("reports", []) + [rep]
    rec["produced_qty"] += qty
    rec["status"] = "COMPLETED" if rec["produced_qty"] >= rec["planned_qty"] else "IN_PROGRESS"
    rec["version"] += 1
    rec["updated_at"] = store.now()
    if rep["batch_no"]:
        store.batches[rep["batch_no"]] = {"batch_no": rep["batch_no"], "work_order_no": no,
                                          "operation_no": rep["operation_no"], "qty": qty,
                                          "consumed_from": rec.get("material_batches", [])}
    out = {"work_order_no": no, "report": rep, "produced_qty": rec["produced_qty"],
           "status": rec["status"], "version": rec["version"]}
    idem.complete(key, out)
    audit(ctx, "REPORT_PROGRESS", no)
    return ok(out, ctx)


@app.get("/v1/trace/{batch_no}")
def trace_batch(batch_no: str, request: Request, aspect: str = "all"):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    if aspect not in ("all", "forward", "backward"):
        return err(error("VALIDATION_ERROR", "aspect 仅支持 all / forward / backward", trace_id=ctx.trace_id))
    b = store.batches.get(batch_no)
    if not b:
        return err(error("NOT_FOUND", f"批次不存在：{batch_no}", trace_id=ctx.trace_id))
    wo = store.work_orders.get(b["work_order_no"], {})
    backward = [{"batch_no": x, "relation": "material_input", "work_order_no": b["work_order_no"]}
                for x in b.get("consumed_from", [])]
    forward = [{"batch_no": k, "work_order_no": v["work_order_no"], "relation": "output_from_same_order"}
               for k, v in store.batches.items()
               if k != batch_no and v["work_order_no"] == b["work_order_no"]]
    inspections = [dict(r) for r in store.inspections.values() if r.get("batch_no") == batch_no]
    data = {
        "batch_no": batch_no,
        "aspect": aspect,
        "mode": "offline-skeleton",
        "work_order": {k: wo.get(k) for k in ("work_order_no", "product_code", "status", "planned_qty", "produced_qty")},
        "backward": backward if aspect in ("all", "backward") else [],
        "forward": forward if aspect in ("all", "forward") else [],
        "reports": [r for r in wo.get("reports", []) if r.get("batch_no") == batch_no],
        "inspections": inspections,
        "chain": "CH-06 工单执行到成本结算闭环 / CH-08 批次追溯与召回",
    }
    return ok(data, ctx)
