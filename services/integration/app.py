"""集成底座最小可用版（T-006）：CloudEvents Inbox、事务性 Outbox、死信与对账。"""
from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "shared"))

from mfg_common.contract_validator import ContractRegistry  # noqa: E402
from mfg_common.errors import envelope, error  # noqa: E402
from mfg_common.http import guard  # noqa: E402
from mfg_common.store import MemoryStore  # noqa: E402

app = FastAPI(title="制造业软件集群 · 集成底座", version="1.0.0",
              description="Outbox/Inbox + 幂等 + 死信 + 对账（ADR-0007）")
store = MemoryStore()
registry = ContractRegistry()


def err(t: tuple[int, dict]) -> JSONResponse:
    return JSONResponse(status_code=t[0], content=t[1])


def ok(data, ctx):
    return envelope(data, trace_id=ctx.trace_id, request_id=ctx.request_id, contract_id=ctx.contract_id)


@app.get("/healthz")
def healthz():
    return {"status": "alive", "service": "integration-core"}


@app.get("/readyz")
def readyz():
    return {"status": "ready", "event_types": len(store.event_types)}


@app.get("/v1/event-catalog")
def event_catalog(request: Request):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    return ok({"items": list(store.event_types.values()), "total": len(store.event_types)}, ctx)


@app.post("/v1/events", status_code=202)
def ingest_event(request: Request, body: dict):
    ctx, e = guard(request, "INGEST_EVENT", idempotency=True, contract=True)
    if e:
        return err(e)
    errs = registry.validate_cloud_event(body)
    if errs:
        return err(error("VALIDATION_ERROR", "；".join(errs), trace_id=ctx.trace_id))
    key = request.headers["Idempotency-Key"]
    rec, status = store.ingest_inbox(ctx.contract_id, key, body)
    store.audit.append(category="INTEGRATION", actor_type="SERVICE", actor_id=body["source"],
                       action="INGEST_EVENT", target_type="CLOUDEVENT", target_id=body["id"],
                       contract_id=ctx.contract_id, result="ACCEPTED" if status == "OK" else "REPLAY",
                       trace_id=ctx.trace_id)
    return ok({"inbox_id": rec["id"], "status": rec["status"], "replay": status == "REPLAY"}, ctx)


@app.get("/v1/inbox")
def list_inbox(request: Request):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    return ok({"items": list(store.inbox.values()), "total": len(store.inbox)}, ctx)


@app.post("/v1/outbox/publish")
def publish_outbox(request: Request):
    ctx, e = guard(request, "RECONCILE")
    if e:
        return err(e)
    n = store.publish_outbox()
    store.audit.append(category="INTEGRATION", actor_type="SERVICE", actor_id=ctx.principal.sub,
                       action="PUBLISH_OUTBOX", target_type="OUTBOX", result="OK",
                       detail={"published": n}, trace_id=ctx.trace_id)
    return ok({"published": n}, ctx)


@app.get("/v1/outbox")
def list_outbox(request: Request, status: str | None = None):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    rows = [r for r in store.outbox.values() if not status or r["status"] == status]
    return ok({"items": rows, "total": len(rows)}, ctx)


@app.post("/v1/dead-letters", status_code=201)
def create_dead_letter(request: Request, body: dict):
    ctx, e = guard(request, "RECONCILE")
    if e:
        return err(e)
    if not {"contract_id", "message_id", "reason_code"} <= set(body):
        return err(error("VALIDATION_ERROR", "缺必填字段", trace_id=ctx.trace_id))
    rec = store.dead_letter(body["contract_id"], body["message_id"], body["reason_code"], body.get("payload", {}))
    store.audit.append(category="INTEGRATION", actor_type="SERVICE", actor_id=ctx.principal.sub,
                       action="DEAD_LETTER", target_type="MESSAGE", target_id=body["message_id"],
                       contract_id=body["contract_id"], result="OK", trace_id=ctx.trace_id)
    return ok(rec, ctx)


@app.get("/v1/dead-letters")
def list_dead_letters(request: Request):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    rows = list(store.dead_letters.values())
    return ok({"items": rows, "total": len(rows)}, ctx)


@app.post("/v1/reconciliations", status_code=201)
def run_reconciliation(request: Request, body: dict):
    ctx, e = guard(request, "RECONCILE")
    if e:
        return err(e)
    if not {"contract_id", "window_start"} <= set(body):
        return err(error("VALIDATION_ERROR", "缺必填字段", trace_id=ctx.trace_id))
    rec = store.reconcile(body["contract_id"], body["window_start"],
                          int(body.get("source_count", 0)), int(body.get("target_count", 0)),
                          body.get("diff_detail"))
    store.audit.append(category="INTEGRATION", actor_type="SERVICE", actor_id=ctx.principal.sub,
                       action="RECONCILE", target_type="IF_CONTRACT", target_id=body["contract_id"],
                       contract_id=body["contract_id"], result=rec["status"], trace_id=ctx.trace_id)
    return ok(rec, ctx)


@app.get("/v1/reconciliations")
def list_reconciliations(request: Request, contract_id: str | None = None):
    ctx, e = guard(request, "READ")
    if e:
        return err(e)
    rows = [r for r in store.reconciliations.values() if not contract_id or r["contract_id"] == contract_id]
    return ok({"items": rows, "total": len(rows)}, ctx)
