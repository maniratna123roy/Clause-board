"""App factory, routers, Origin checks, lifespan, denied-access audit."""

import asyncio
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.api.routers import (
    access,
    ai,
    auth,
    cases,
    comments,
    dashboard,
    dev,
    documents,
    files,
    findings,
    firm,
    reviews,
)
from app.core.config import get_settings
from app.core.errors import AppError, app_error_handler
from app.core.logging import configure_logging, get_logger
from app.db import connection as db
from app.db.migrate import apply_migrations
from app.realtime import ws as ws_router
from app.realtime.hub import hub
from app.security.sessions import COOKIE_NAME, user_for_token
from app.services import ai as ai_service
from app.services import audit as audit_service

_CASE_PATH = re.compile(r"/api/v1/cases/([^/]+)")


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    settings.blob_dir.mkdir(parents=True, exist_ok=True)
    settings.key_dir.mkdir(parents=True, exist_ok=True)
    apply_migrations(settings.database_path)
    configure_logging()
    hub.set_loop(asyncio.get_running_loop())
    try:
        with db.write_tx() as conn:
            ai_service.fail_running_on_startup(conn)
    except Exception:  # noqa: BLE001 - startup recovery must not block boot
        get_logger("startup").info("ai_recovery_skipped")
    get_logger("startup").info("startup", db=str(settings.database_path))
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Clauseboard", version="0.1.0", lifespan=lifespan)
    for router in (auth.router, cases.router, firm.router, access.router,
                   files.router, documents.router, comments.router, findings.router,
                   reviews.router, ai.router, dashboard.router, dev.router):
        app.include_router(router, prefix="/api/v1")
    app.include_router(ws_router.router)

    app.add_exception_handler(AppError, app_error_handler)

    @app.exception_handler(HTTPException)
    async def _http_error(_: Request, exc: HTTPException) -> JSONResponse:
        code = {
            401: "unauthorized", 403: "forbidden", 404: "not_found",
            409: "conflict", 422: "validation",
        }.get(exc.status_code, "error")
        message = "Not found." if code == "not_found" else "Request failed."
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": code, "message": message}},
        )

    settings = get_settings()

    @app.middleware("http")
    async def _origin_and_denial_guard(request: Request, call_next):
        origin = request.headers.get("origin")
        if (
            request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and origin is not None
            and origin not in settings.origins
        ):
            return JSONResponse(
                status_code=403,
                content={"error": {"code": "forbidden", "message": "Origin not allowed."}},
            )
        response = await call_next(request)
        if response.status_code in (403, 404) and "/cases/" in request.url.path:
            _record_denied(request)
        return response

    return app


def _record_denied(request: Request) -> None:
    match = _CASE_PATH.match(request.url.path)
    token = request.cookies.get(COOKIE_NAME)
    if match is None or token is None:
        return
    try:
        with db.read() as conn:
            user = user_for_token(conn, token)
        if user is None:
            return
        with db.write_tx() as conn:
            audit_service.record(
                conn, actor_id=user["id"], case_id=match.group(1),
                action="access.denied", object_type="case", object_id=match.group(1),
            )
    except Exception:  # noqa: BLE001 - auditing must never break a response
        get_logger("audit").info("denied_audit_skipped")


app = create_app()
