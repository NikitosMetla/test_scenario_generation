from __future__ import annotations

import asyncio
import uuid

from aio_pika.abc import AbstractIncomingMessage
from loguru import logger
from pydantic import ValidationError
from tsgs_common.correlation import REQUEST_ID_HEADER, new_request_id
from tsgs_common.logging import setup_logging
from tsgs_common.rabbitmq import RabbitMqBroker

from indexing_service.core.factory import get_pipeline, get_vector_store
from indexing_service.db.repositories import DocumentRepository, IngestJobRepository
from indexing_service.db.session import dispose_engine, get_sessionmaker
from indexing_service.messages import (
    INDEXING_DLQ,
    INDEXING_DLX,
    INDEXING_EXCHANGE,
    INDEXING_QUEUE,
    INDEXING_QUEUE_ARGUMENTS,
    INGEST_ROUTING_KEY,
    IngestMessage,
)
from indexing_service.settings import get_settings


def _message_request_id(message: AbstractIncomingMessage) -> str:
    raw = (message.headers or {}).get(REQUEST_ID_HEADER)
    if isinstance(raw, bytes):
        raw = raw.decode()
    if isinstance(raw, str) and raw:
        return raw
    return new_request_id()


async def _process(payload: IngestMessage) -> int:
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session, session.begin():
        job = await IngestJobRepository(session).get(uuid.UUID(payload.job_id))
        if job is None:
            raise RuntimeError(f"Ingest job {payload.job_id} not found.")
        await IngestJobRepository(session).mark_running(job)

    count = await get_pipeline().run(payload)

    async with sessionmaker() as session, session.begin():
        jobs = IngestJobRepository(session)
        documents = DocumentRepository(session)
        job = await jobs.get(uuid.UUID(payload.job_id))
        if job is not None:
            await jobs.mark_succeeded(job)
        document = await documents.get(uuid.UUID(payload.document_id))
        if document is not None:
            await documents.mark_indexed(document)
    return count


async def _mark_failed(payload: IngestMessage, error: str) -> None:
    sessionmaker = get_sessionmaker()
    async with sessionmaker() as session, session.begin():
        jobs = IngestJobRepository(session)
        job = await jobs.get(uuid.UUID(payload.job_id))
        if job is not None:
            await jobs.mark_failed(job, error)


async def _handle(message: AbstractIncomingMessage) -> None:
    with logger.contextualize(request_id=_message_request_id(message)):
        try:
            payload = IngestMessage.model_validate_json(message.body)
        except ValidationError as exc:
            logger.error("Malformed ingest message: {}", exc)
            await message.reject(requeue=False)
            return
        try:
            count = await _process(payload)
            await message.ack()
            logger.info(
                "Indexed {} chunks for document {}.", count, payload.document_id
            )
        except Exception as exc:
            logger.exception("Indexing failed for document {}.", payload.document_id)
            await _mark_failed(payload, str(exc))
            await message.reject(requeue=False)


async def main() -> None:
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
    await broker.consume(
        INDEXING_QUEUE,
        _handle,
        prefetch_count=1,
        arguments=INDEXING_QUEUE_ARGUMENTS,
    )
    logger.info("indexing-worker started.")
    try:
        await asyncio.Future()
    finally:
        await broker.close()
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
