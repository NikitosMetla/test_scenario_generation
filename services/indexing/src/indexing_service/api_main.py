from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from tsgs_common.auth import InternalApiKeyMiddleware
from tsgs_common.correlation import CorrelationMiddleware
from tsgs_common.errors import register_error_handlers
from tsgs_common.logging import setup_logging
from tsgs_common.rabbitmq import RabbitMqBroker

from indexing_service.api.v1 import documents, jobs, search
from indexing_service.core.factory import get_vector_store
from indexing_service.db.session import dispose_engine
from indexing_service.mcp_server import mcp
from indexing_service.messages import (
    INDEXING_DLQ,
    INDEXING_DLX,
    INDEXING_EXCHANGE,
    INDEXING_QUEUE,
    INGEST_ROUTING_KEY,
)
from indexing_service.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    setup_logging(settings.log_level)
    await get_vector_store().ensure_collection()
    broker = RabbitMqBroker(settings.rabbitmq_url)
    await broker.connect()
    await broker.declare_topology(
        exchange=INDEXING_EXCHANGE,
        queue=INDEXING_QUEUE,
        routing_key=INGEST_ROUTING_KEY,
        dead_letter_exchange=INDEXING_DLX,
        dead_letter_queue=INDEXING_DLQ,
    )
    app.state.broker = broker
    async with mcp.session_manager.run():
        try:
            yield
        finally:
            await broker.close()
            await dispose_engine()


def create_app() -> FastAPI:
    app = FastAPI(title="indexing-service", lifespan=lifespan)
    app.add_middleware(CorrelationMiddleware)
    register_error_handlers(app)
    app.include_router(documents.router)
    app.include_router(jobs.router)
    app.include_router(search.router)
    mcp_app = mcp.streamable_http_app()
    mcp_app.add_middleware(InternalApiKeyMiddleware)
    app.mount("/mcp", mcp_app)
    return app


app = create_app()
