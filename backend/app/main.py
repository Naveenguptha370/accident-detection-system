"""FastAPI application entrypoint for SentinelRoad AI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_auth import router as auth_router
from app.api.routes_cameras import router as cameras_router
from app.api.routes_detection import router as detection_router
from app.api.routes_incidents import router as incidents_router
from app.api.routes_operations import (
    alerts_router,
    dashboard_router,
    responders_router,
    settings_router,
    ws_router,
)
from app.api.routes_video import router as video_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging_config import configure_logging
from app.core.rate_limiter import RateLimitMiddleware
from app.database.seed import seed_database
from app.database.session import SessionLocal, init_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    configure_logging("DEBUG" if settings.debug else "INFO")
    settings.ensure_directories()
    init_db()
    with SessionLocal() as db:
        seed_database(db)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=(
            "Real-Time Accident Detection and Emergency Alert System with multi-stage "
            "temporal collision analysis, human-in-the-loop verification, interactive GPS mapping, "
            "and role-based responder dispatch."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RateLimitMiddleware, requests_per_minute=settings.rate_limit_per_minute)
    register_exception_handlers(app)

    @app.get("/health", tags=["Health"])
    @app.get("/api/health", tags=["Health"])
    def health_check():
        return {
            "status": "ok",
            "service": "sentinelroad-ai-backend",
            "version": "1.0.0",
            "human_verification_required": settings.require_human_verification_for_dispatch,
        }

    prefix = settings.api_prefix
    app.include_router(auth_router, prefix=prefix)
    app.include_router(cameras_router, prefix=prefix)
    app.include_router(video_router, prefix=prefix)
    app.include_router(detection_router, prefix=prefix)
    app.include_router(incidents_router, prefix=prefix)
    app.include_router(alerts_router, prefix=prefix)
    app.include_router(responders_router, prefix=prefix)
    app.include_router(dashboard_router, prefix=prefix)
    app.include_router(settings_router, prefix=prefix)
    app.include_router(ws_router)
    return app


app = create_app()
