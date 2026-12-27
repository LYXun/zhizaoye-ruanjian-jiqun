"""生产执行路由：工单、派工、工位、防错、安灯、停机与交接班。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_db, get_settings, handle_write, require, trace_id
from app.envelope import ok
from app.services import production as svc

router = APIRouter(tags=["production"])


@router.get("/v1/work-orders")
def list_work_orders(status: str | None = None, page: int = 1, page_size: int = 50,
                     claims=Depends(require("master.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.list_work_orders(db, status=status, page=page, page_size=min(page_size, 200)), tid)


@router.get("/v1/work-orders/{wo_no}")
def work_order_detail(wo_no: str, claims=Depends(require("master.read")),
                      db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.work_order_detail(db, wo_no), tid)


@router.post("/v1/work-orders")
async def create_work_order(request: Request, claims=Depends(require("wo.create")),
                            settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "wo.create", settings,
        lambda b, a, t, k, f, c: svc.create_work_order(db, b, actor=a, trace_id=t, key=k, fp=f, contract_id=c),
    )


@router.post("/v1/work-orders/{wo_no}/transition")
async def transition_work_order(wo_no: str, request: Request, claims=Depends(require("wo.release")),
                                settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "wo.release", settings,
        lambda b, a, t, k, f, c: svc.transition_work_order(db, wo_no, b, actor=a, trace_id=t,
                                                           key=k, fp=f, contract_id=c),
    )


@router.get("/v1/dispatch")
def list_dispatch(wo_no: str | None = None, claims=Depends(require("master.read")),
                  db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.list_dispatch(db, wo_no=wo_no), tid)


@router.post("/v1/dispatch")
async def create_dispatch(request: Request, claims=Depends(require("dispatch.create")),
                          settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "dispatch.create", settings,
        lambda b, a, t, k, f, c: svc.create_dispatch(db, b, actor=a, trace_id=t, key=k, fp=f, contract_id=c),
    )


@router.get("/v1/station/{dispatch_no}")
def station_view(dispatch_no: str, claims=Depends(require("master.read")),
                 db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.station_view(db, dispatch_no), tid)


@router.post("/v1/station/report")
async def station_report(request: Request, claims=Depends(require("station.report")),
                         settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "station.report", settings,
        lambda b, a, t, k, f, c: svc.station_report(db, b, actor=a, trace_id=t, key=k, fp=f, contract_id=c),
    )


@router.post("/v1/fai")
async def record_fai(request: Request, claims=Depends(require("fai.record")),
                     settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "fai.record", settings,
        lambda b, a, t, k, f, c: svc.record_fai(db, b, actor=a, trace_id=t, key=k, fp=f, contract_id=c),
    )


@router.post("/v1/parameters")
async def record_parameter(request: Request, claims=Depends(require("parameter.write")),
                           settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "parameter.write", settings,
        lambda b, a, t, k, f, c: svc.record_parameter(db, b, actor=a, trace_id=t, key=k, fp=f, contract_id=c),
    )


@router.get("/v1/andon")
def list_andon(status: str | None = None, claims=Depends(require("master.read")),
               db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.list_andon(db, status=status), tid)


@router.post("/v1/andon")
async def raise_andon(request: Request, claims=Depends(require("andon.raise")),
                      settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "andon.raise", settings,
        lambda b, a, t, k, f, c: svc.raise_andon(db, b, actor=a, trace_id=t, key=k, fp=f, contract_id=c),
    )


@router.post("/v1/andon/{andon_no}/action")
async def andon_action(andon_no: str, request: Request, claims=Depends(require("andon.respond")),
                       settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "andon.respond", settings,
        lambda b, a, t, k, f, c: svc.andon_action(db, andon_no, b, actor=a, trace_id=t,
                                                  key=k, fp=f, contract_id=c),
    )


@router.get("/v1/downtime")
def list_downtime(claims=Depends(require("master.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.list_downtime(db), tid)


@router.post("/v1/downtime")
async def record_downtime(request: Request, claims=Depends(require("parameter.write")),
                          settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "parameter.write", settings,
        lambda b, a, t, k, f, c: svc.record_downtime(db, b, actor=a, trace_id=t, key=k, fp=f, contract_id=c),
    )


@router.get("/v1/handovers")
def list_handovers(claims=Depends(require("master.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.list_handovers(db), tid)


@router.post("/v1/handovers")
async def create_handover(request: Request, claims=Depends(require("station.report")),
                          settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "station.report", settings,
        lambda b, a, t, k, f, c: svc.create_handover(db, b, actor=a, trace_id=t, key=k, fp=f, contract_id=c),
    )
