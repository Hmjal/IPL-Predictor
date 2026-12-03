"""FastAPI application entry point with lifespan model loading and structured logging."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.health import router as health_router
from app.api.v1.history import router as history_router
from app.api.v1.model import router as model_router
from app.api.v1.players import router as players_router
from app.api.v1.predict import router as predict_router
from app.api.v1.teams import router as teams_router
from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.logging import RequestLoggingMiddleware, configure_logging
from app.db import mongo
from app.db.mongo import MongoManager
from app.ml import model_loader
from app.ml.model_loader import ModelRegistry


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Load ML artifacts and connect MongoDB once at startup."""
    configure_logging(settings.log_level)
    registry = ModelRegistry(
        artifacts_dir=settings.model_artifacts_dir,
        expected_schema_version=settings.expected_schema_version,
    )
    registry.load_all()
    model_loader.model_registry = registry

    db_manager = MongoManager(uri=settings.mongo_uri, db_name=settings.mongo_db_name)
    db_manager.connect()
    mongo.mongo_manager = db_manager
    yield
    db_manager.close()
    mongo.mongo_manager = None
    model_loader.model_registry = None


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    docs_url="/docs",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_exception_handlers(app)

app.include_router(health_router, prefix="/api/v1")
app.include_router(predict_router, prefix="/api/v1")
app.include_router(teams_router, prefix="/api/v1")
app.include_router(players_router, prefix="/api/v1")
app.include_router(model_router, prefix="/api/v1")
app.include_router(history_router, prefix="/api/v1")
