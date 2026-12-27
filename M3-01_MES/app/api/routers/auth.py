"""认证与用户路由。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import auth, body_json, contract_guard, get_db, get_settings, require, trace_id
from app.envelope import ok
from app.errors import MesError, raise_if
from app.services import auth as svc

router = APIRouter(prefix="/v1/auth", tags=["auth"])


@router.post("/login")
async def login(request: Request, db=Depends(get_db), settings=Depends(get_settings),
                tid=Depends(trace_id)):
    contract_guard(request, settings)
    body = body_json(await request.body())
    raise_if(not body.get("username") or not body.get("password"), "VALIDATION_ERROR", "缺少用户名或密码")
    try:
        data = svc.login(db, body["username"], body["password"], settings,
                         ip=request.client.host if request.client else "",
                         ua=request.headers.get("User-Agent", ""), trace_id=tid)
    except MesError as exc:
        if exc.code == "AUTH_INVALID_CREDENTIALS":
            with db.transaction(for_update=f"login-audit:{body['username']}") as (_, cur):
                from app.services.common import audit
                audit(cur, actor=body["username"], action="LOGIN_FAILED", target_type="USER",
                      target_id=body["username"], trace_id=tid, result="DENIED")
        raise
    return ok(data, tid)


@router.post("/logout")
def logout(request: Request, claims=Depends(auth),
           db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.logout(db, claims, tid), tid)


@router.get("/me")
def me(claims=Depends(require("master.read")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.me(db, claims), tid)


@router.get("/users")
def users(claims=Depends(require("admin.write")), db=Depends(get_db), tid=Depends(trace_id)):
    return ok(svc.list_users(db), tid)
