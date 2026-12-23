"""CivicLens AI FastAPI application entrypoint."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.config import get_settings
from backend.database import ensure_indexes, get_mongo_client
from backend.routers import ai, auth, complaints, genai, notifications, public
from backend.services.ai_service import get_predictor
from backend.services.priority_service import get_priority_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize MongoDB indexes and warm up AI services on startup."""
    settings = get_settings()
    settings.resolved_jwt_secret()
    ensure_indexes()
    get_predictor()
    get_priority_service()
    yield


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "CivicLens AI backend API for citizen civic issue reporting, "
            "YOLOv11 multi-issue visual detection, priority scoring, and admin triage."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_security_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    app.include_router(auth.router)
    app.include_router(complaints.router)
    app.include_router(ai.router)
    app.include_router(notifications.router)
    app.include_router(public.router)
    app.include_router(genai.router)

    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/uploads/complaints", StaticFiles(directory=str(settings.upload_dir)), name="uploaded_complaints")

    @app.get("/health", tags=["Health"])
    def health_check() -> dict[str, Any]:
        """Verify API liveness, MongoDB connectivity, and loaded AI models."""
        mongo_ok = False
        try:
            get_mongo_client().admin.command("ping")
            mongo_ok = True
        except Exception:
            mongo_ok = False
        model_info = get_predictor().model_status()
        return {
            "status": "ok" if mongo_ok else "degraded",
            "mongodb_connected": mongo_ok,
            "loaded_models": list(model_info["loaded_models"].keys()),
            "unavailable_models": model_info["unavailable_models"],
            "priority_mode": get_priority_service().mode,
        }

    return app


app = create_app()
