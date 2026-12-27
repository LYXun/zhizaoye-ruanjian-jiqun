"""分析、合规与审计查询路由。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_db, require, trace_id
from app.envelope import ok
from app.services import analytics as svc

router = APIRouter(tags=["analytics"])


@router.get("/v1/analytics/dashboard")
def dashboard(claims=Depends(require("master.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.dashboard(db), tid)


@router.get("/v1/analytics/oee")
def oee(claims=Depends(require("analytics.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.oee_report(db), tid)


@router.get("/v1/analytics/kpi")
def kpi(claims=Depends(require("analytics.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.kpi_report(db), tid)


@router.get("/v1/analytics/compliance")
def compliance(claims=Depends(require("analytics.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.compliance(db), tid)


@router.get("/v1/audit")
def audit(page: int = 1, page_size: int = 50, target_type: str | None = None,
          actor: str | None = None, claims=Depends(require("audit.read")),
          db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.audit_query(db, page=page, page_size=min(page_size, 200),
                              target_type=target_type, actor=actor), tid)
