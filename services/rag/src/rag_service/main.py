from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from tsgs_common.auth import InternalApiKeyMiddleware
from tsgs_common.correlation import CorrelationMiddleware
from tsgs_common.errors import register_error_handlers
from tsgs_common.logging import setup_logging

from rag_service.api.v1 import generate
from rag_service.mcp_server import mcp
from rag_service.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    setup_logging(settings.log_level)
    async with mcp.session_manager.run():
        yield


def create_app() -> FastAPI:
    app = FastAPI(title="rag-service", lifespan=lifespan)
    app.add_middleware(CorrelationMiddleware)
    register_error_handlers(app)
    app.include_router(generate.router)
    mcp_app = mcp.streamable_http_app()
    mcp_app.add_middleware(InternalApiKeyMiddleware)
    app.mount("/mcp", mcp_app)
    return app


app = create_app()
