"""存活、就绪与项目元数据。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_db, get_settings, trace_id
from app.envelope import ok
from app.errors import MesError, raise_if

router = APIRouter(tags=["health"])


@router.get("/healthz")
def healthz(db=Depends(get_db), settings=Depends(get_settings), tid=Depends(trace_id)):
    with db.read() as (_, cur):
        cur.execute("SELECT 1 AS ok")
        raise_if(cur.fetchone() is None, "DB_ERROR")
    return ok({"status": "UP", "project": settings["project"], "env": settings["env"]}, tid)


@router.get("/readyz")
def readyz(db=Depends(get_db), settings=Depends(get_settings), tid=Depends(trace_id)):
    from app.audit import verify_chain
    with db.read() as (conn, cur):
        cur.execute("SELECT count(*) AS n FROM schema_migrations")
        migrations = cur.fetchone()["n"]
        chain = verify_chain(conn)
    raise_if(migrations < 8, "DB_ERROR", {"migrations": migrations})
    raise_if(not chain["intact"], "DB_ERROR", {"audit_chain": chain})
    return ok({"status": "READY", "migrations": migrations, "audit_chain": chain}, tid)


@router.get("/v1/meta")
def meta(settings=Depends(get_settings), tid=Depends(trace_id)):
    return ok({
        "project": settings["project"], "version": settings["version"],
        "contract_id": settings["security"]["contract_id"],
        "standards": ["ISA-95/IEC 62264", "MESA-11", "ISA-88", "ISO 22400",
                      "ISA-18.2", "ISA-101", "GS1/EPCIS", "IATF 16949", "ALCOA+"],
        "security": {"default_deny": settings["security"]["default_deny"],
                     "require_contract_header": settings["security"]["require_contract_header"],
                     "require_idempotency_key": settings["security"]["require_idempotency_key"]},
    }, tid)
