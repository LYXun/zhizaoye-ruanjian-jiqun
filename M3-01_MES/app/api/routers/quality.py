"""质量检验、NCR 与电子签名放行路由。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_db, get_settings, handle_write, require, trace_id
from app.envelope import ok
from app.services import quality as svc

router = APIRouter(prefix="/v1/quality", tags=["quality"])


@router.get("/overview")
def overview(claims=Depends(require("master.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.overview(db), tid)


@router.post("/inspections")
async def record_inspection(request: Request, claims=Depends(require("inspection.record")),
                            settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "inspection.record", settings,
        lambda b, a, t, k, f, c: svc.record_inspection(db, b, actor=a, trace_id=t, key=k, fp=f, contract_id=c),
    )


@router.post("/ncr/{ncr_no}/disposition")
async def disposition_ncr(ncr_no: str, request: Request, claims=Depends(require("ncr.disposition")),
                          settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "ncr.disposition", settings,
        lambda b, a, t, k, f, c: svc.disposition_ncr(db, ncr_no, b, actor=a, trace_id=t,
                                                     key=k, fp=f, contract_id=c),
    )


@router.post("/holds/{hold_no}/release")
async def release_hold(hold_no: str, request: Request, claims=Depends(require("hold.release")),
                       settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "hold.release", settings,
        lambda b, a, t, k, f, c: svc.release_hold(db, hold_no, b, actor=a, trace_id=t,
                                                  key=k, fp=f, contract_id=c),
    )
