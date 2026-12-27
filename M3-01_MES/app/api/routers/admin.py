"""演示数据复位（仅 dev 环境 + ADMIN 权限，生产环境拒绝）。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_db, get_settings, require, trace_id
from app.envelope import ok
from app.errors import raise_if
from app.services.common import audit

router = APIRouter(prefix="/v1/admin", tags=["admin"])


@router.post("/reset")
def reset(request: Request, claims=Depends(require("admin.write")),
          settings=Depends(get_settings), db=Depends(get_db), tid=Depends(trace_id)):
    raise_if(settings["env"] != "dev", "AUTH_FORBIDDEN", "演示复位仅允许 dev 环境")
    from db.seed_loader import load
    result = load(settings)
    with db.transaction(for_update="m3-01-mes-seed") as (_, cur):
        audit(cur, actor=claims["sub"], action="RESET_DEMO", target_type="PLANT",
              target_id=settings["project"], trace_id=tid, detail={"seed_version": result["seed_version"]})
    return ok({"seed_version": result["seed_version"], "loaded": result["loaded"]}, tid)
