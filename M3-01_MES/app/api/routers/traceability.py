"""追溯、召回、电子批记录与集成事件路由。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_db, get_settings, handle_write, require, trace_id
from app.envelope import ok
from app.services import traceability as svc

router = APIRouter(tags=["traceability"])


@router.get("/v1/trace/{batch_no}")
def trace_batch(batch_no: str, claims=Depends(require("trace.read")),
                db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.trace_batch(db, batch_no), tid)


@router.get("/v1/trace/{batch_no}/recall")
def recall(batch_no: str, window_hours: int = 24, claims=Depends(require("trace.read")),
           db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.recall_report(db, batch_no, window_hours=window_hours), tid)


@router.get("/v1/ebr/{ebr_no}")
def ebr(ebr_no: str, claims=Depends(require("trace.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.ebr_view(db, ebr_no), tid)


@router.post("/v1/ebr/{ebr_no}/sign")
async def ebr_sign(ebr_no: str, request: Request, claims=Depends(require("ebr.sign")),
                   settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "ebr.sign", settings,
        lambda b, a, t, k, f, c: svc.ebr_sign(db, ebr_no, b, actor=a, trace_id=t, key=k, fp=f, contract_id=c),
    )


@router.get("/v1/epcis")
def epcis(batch_no: str | None = None, claims=Depends(require("trace.read")),
          db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.list_epcis(db, batch_no=batch_no), tid)


@router.get("/v1/integration")
def integration(claims=Depends(require("trace.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.list_integration(db), tid)
