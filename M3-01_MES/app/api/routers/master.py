"""主数据只读路由（白名单表名，防注入）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_db, require, trace_id
from app.envelope import ok
from app.errors import raise_if
from app.services.common import many

router = APIRouter(prefix="/v1/master", tags=["master"])

ALLOWED = {
    "plants", "areas", "lines", "work_centers", "equipment", "shifts", "personnel",
    "materials", "material_lots", "bom", "routes", "route_operations", "sop_steps",
    "defect_codes", "reason_codes", "quality_plans", "inspection_characters",
    "parameter_specs", "contract_registry",
}


@router.get("")
def master_all(claims=Depends(require("master.read")), db=Depends(get_db), tid=Depends(trace_id)):
    with db.read() as (_, cur):
        return ok({t: many(cur, f'SELECT * FROM "{t}" ORDER BY 1') for t in sorted(ALLOWED)}, tid)


@router.get("/{resource}")
def master_resource(resource: str, claims=Depends(require("master.read")),
                    db=Depends(get_db), tid=Depends(trace_id)):
    raise_if(resource not in ALLOWED, "NOT_FOUND", {"resource": resource})
    with db.read() as (_, cur):
        return ok(many(cur, f'SELECT * FROM "{resource}" ORDER BY 1'), tid)
