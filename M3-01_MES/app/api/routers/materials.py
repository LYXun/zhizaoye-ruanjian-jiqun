"""物料与在制品路由。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_db, get_settings, handle_write, require, trace_id
from app.envelope import ok
from app.services import materials as svc

router = APIRouter(prefix="/v1/materials", tags=["materials"])


@router.get("/overview")
def overview(claims=Depends(require("master.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.overview(db), tid)


@router.get("/kit/{wo_no}")
def kit(wo_no: str, claims=Depends(require("master.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.kit_check_read(db, wo_no), tid)


@router.post("/issue")
async def issue(request: Request, claims=Depends(require("material.issue")),
                settings=Depends(get_settings), db=Depends(get_db)):
    return await handle_write(
        request, claims, "material.issue", settings,
        lambda b, a, t, k, f, c: svc.material_issue(db, b, actor=a, trace_id=t, key=k, fp=f, contract_id=c),
    )
