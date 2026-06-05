from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from tsgs_common.correlation import CorrelationMiddleware
from tsgs_common.errors import register_error_handlers
from tsgs_common.logging import setup_logging
from tsgs_common.rabbitmq import RabbitMqBroker

from agent_service.api.v1 import generation
from agent_service.db.session import dispose_engine
from agent_service.messages import (
    AGENT_EXCHANGE,
    GENERATE_ROUTING_KEY,
    GENERATION_QUEUE,
)
from agent_service.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    setup_logging(settings.log_level)
    broker = RabbitMqBroker(settings.rabbitmq_url)
    await broker.connect()
    await broker.declare_topology(
        exchange=AGENT_EXCHANGE,
        queue=GENERATION_QUEUE,
        routing_key=GENERATE_ROUTING_KEY,
    )
    app.state.broker = broker
    try:
        yield
    finally:
        await broker.close()
        await dispose_engine()


def create_app() -> FastAPI:
    app = FastAPI(title="agent-service", lifespan=lifespan)
    app.add_middleware(CorrelationMiddleware)
    register_error_handlers(app)
    app.include_router(generation.router)
    return app


app = create_app()
