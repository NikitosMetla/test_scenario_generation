from __future__ import annotations

import asyncio

from aio_pika.abc import AbstractIncomingMessage
from loguru import logger
from pydantic import ValidationError
from tsgs_common.correlation import REQUEST_ID_HEADER, new_request_id, set_request_id
from tsgs_common.logging import setup_logging
from tsgs_common.rabbitmq import RabbitMqBroker

from agent_service.core.factory import get_orchestrator
from agent_service.db.session import dispose_engine
from agent_service.messages import (
    AGENT_EXCHANGE,
    GENERATE_ROUTING_KEY,
    GENERATION_QUEUE,
    GenerationMessage,
)
from agent_service.settings import get_settings


def _message_request_id(message: AbstractIncomingMessage) -> str:
    raw = (message.headers or {}).get(REQUEST_ID_HEADER)
    if isinstance(raw, bytes):
        raw = raw.decode()
    if isinstance(raw, str) and raw:
        return raw
    return new_request_id()


async def _handle(message: AbstractIncomingMessage) -> None:
    request_id = _message_request_id(message)
    set_request_id(request_id)
    with logger.contextualize(request_id=request_id):
        try:
            payload = GenerationMessage.model_validate_json(message.body)
        except ValidationError as exc:
            logger.error("Malformed generation message: {}", exc)
            await message.reject(requeue=False)
            return
        try:
            await get_orchestrator().run(payload.request_uuid)
            await message.ack()
        except Exception:
            logger.exception(
                "Generation job failed for {}.", payload.request_uuid
            )
            await message.reject(requeue=False)


async def main() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)
    broker = RabbitMqBroker(settings.rabbitmq_url)
    await broker.connect()
    await broker.declare_topology(
        exchange=AGENT_EXCHANGE,
        queue=GENERATION_QUEUE,
        routing_key=GENERATE_ROUTING_KEY,
    )
    await broker.consume(GENERATION_QUEUE, _handle, prefetch_count=1)
    logger.info("agent-worker started.")
    try:
        await asyncio.Future()
    finally:
        await broker.close()
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
