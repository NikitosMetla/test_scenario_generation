from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from tsgs_common.correlation import CorrelationMiddleware
from tsgs_common.errors import register_error_handlers
from tsgs_common.logging import setup_logging

from status_service.api.v1 import events, ws
from status_service.db.session import dispose_engine
from status_service.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    setup_logging(settings.log_level)
    try:
        yield
    finally:
        await dispose_engine()


def create_app() -> FastAPI:
    app = FastAPI(title="status-service", lifespan=lifespan)
    app.add_middleware(CorrelationMiddleware)
    register_error_handlers(app)
    app.include_router(events.router)
    app.include_router(ws.router)
    return app


app = create_app()
