"""FastAPI application entrypoint for PatramIQ."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.dashboard import router as dashboard_router
from app.api.documents import router as documents_router
from app.api.evaluation import router as evaluation_router
from app.api.health import router as health_router
from app.api.qa import router as qa_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.session import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    settings.ensure_directories()
    init_db()
    yield


app = FastAPI(
    title="PatramIQ API",
    description="Intelligent Document Knowledge Engine powered by BharatGen Patram 1.5",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(documents_router)
app.include_router(qa_router)
app.include_router(dashboard_router)
app.include_router(evaluation_router)
