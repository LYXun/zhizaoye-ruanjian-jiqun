"""M3-01 MES 商业交付版 FastAPI 应用工厂。"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError

from app.api.routers import (admin, analytics, auth, health, master, materials,
                             production, quality, traceability)
from app.config import load_settings
from app.db import Database
from app.envelope import fail, new_trace_id
from app.errors import MesError

logger = logging.getLogger("m3_01_mes")


def create_app(settings: dict | None = None) -> FastAPI:
    settings = settings or load_settings()
    db = Database(settings)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        logger.info("M3-01 MES starting (env=%s, db=%s:%s/%s)",
                    settings["env"], settings["database"]["host"],
                    settings["database"]["port"], settings["database"]["name"])
        yield
        db.close()

    app = FastAPI(
        title=settings["api"]["title"],
        version=settings["version"],
        description="ISA-95 / MESA-11 / ISO 22400 / ISA-88 / GS1-EPCIS / ALCOA+ 商业交付级 MES 后端",
        docs_url=settings["api"]["docs_url"],
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.db = db

    @app.middleware("http")
    async def trace_middleware(request: Request, call_next):
        tid = request.headers.get("X-Trace-Id") or new_trace_id()
        request.state.trace_id = tid
        response = await call_next(request)
        response.headers["X-Trace-Id"] = tid
        return response

    @app.exception_handler(MesError)
    async def mes_error_handler(request: Request, exc: MesError):
        return fail(exc, getattr(request.state, "trace_id", ""))

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        return fail(MesError("VALIDATION_ERROR", exc.errors()), getattr(request.state, "trace_id", ""))

    @app.exception_handler(Exception)
    async def unexpected_handler(request: Request, exc: Exception):
        logger.exception("unhandled error: %s", exc)
        return fail(MesError("INTERNAL_ERROR", str(exc)), getattr(request.state, "trace_id", ""))

    for mod in (health, auth, master, production, materials, quality, traceability, analytics, admin):
        app.include_router(mod.router)

    return app


app = create_app()
