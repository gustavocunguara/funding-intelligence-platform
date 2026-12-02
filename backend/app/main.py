from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, ai, auth, health, meta, opportunities, organizations
from app.core.config import get_settings
from app.core.csrf import OriginCheckMiddleware


def create_app() -> FastAPI:
    settings = get_settings()
    key = settings.secret_key.get_secret_value()
    if settings.is_production and (len(key) < 32 or "change-me" in key or "dev-only" in key):
        raise RuntimeError("FIP_SECRET_KEY must be a long random value in production")
    app = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        docs_url=None if settings.is_production else "/api/docs",
        openapi_url=None if settings.is_production else "/api/openapi.json",
    )
    app.add_middleware(OriginCheckMiddleware, allowed_origins=settings.cors_origins)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(health.router, prefix="/api")
    app.include_router(meta.router)
    app.include_router(auth.router)
    app.include_router(organizations.router)
    app.include_router(opportunities.router)
    app.include_router(admin.router)
    app.include_router(ai.router)
    return app


app = create_app()
