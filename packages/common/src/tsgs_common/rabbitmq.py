from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import aio_pika
from aio_pika.abc import AbstractIncomingMessage, AbstractRobustConnection

MessageHandler = Callable[[AbstractIncomingMessage], Awaitable[None]]


class RabbitMqBroker:
    def __init__(self, url: str) -> None:
        self._url = url
        self._connection: AbstractRobustConnection | None = None

    async def connect(self) -> None:
        if self._connection is None or self._connection.is_closed:
            self._connection = await aio_pika.connect_robust(self._url)

    async def close(self) -> None:
        if self._connection is not None and not self._connection.is_closed:
            await self._connection.close()
            self._connection = None

    async def _require_connection(self) -> AbstractRobustConnection:
        if self._connection is None or self._connection.is_closed:
            await self.connect()
        if self._connection is None:
            raise RuntimeError("RabbitMQ connection is not established.")
        return self._connection

    async def declare_topology(
        self,
        exchange: str,
        queue: str,
        routing_key: str,
        dead_letter_exchange: str | None = None,
        dead_letter_queue: str | None = None,
    ) -> None:
        connection = await self._require_connection()
        channel = await connection.channel()
        ex = await channel.declare_exchange(
            exchange, aio_pika.ExchangeType.DIRECT, durable=True
        )
        arguments: dict[str, Any] = {}
        if dead_letter_exchange and dead_letter_queue:
            dlx = await channel.declare_exchange(
                dead_letter_exchange, aio_pika.ExchangeType.DIRECT, durable=True
            )
            dlq = await channel.declare_queue(dead_letter_queue, durable=True)
            await dlq.bind(dlx, routing_key=routing_key)
            arguments["x-dead-letter-exchange"] = dead_letter_exchange
        q = await channel.declare_queue(
            queue, durable=True, arguments=arguments or None
        )
        await q.bind(ex, routing_key=routing_key)
        await channel.close()

    async def publish(
        self,
        exchange: str,
        routing_key: str,
        body: bytes,
        content_type: str = "application/json",
        headers: dict[str, Any] | None = None,
    ) -> None:
        connection = await self._require_connection()
        channel = await connection.channel()
        ex = await channel.declare_exchange(
            exchange, aio_pika.ExchangeType.DIRECT, durable=True
        )
        message = aio_pika.Message(
            body=body,
            content_type=content_type,
            headers=headers or {},
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        await ex.publish(message, routing_key=routing_key)
        await channel.close()

    async def consume(
        self,
        queue: str,
        handler: MessageHandler,
        prefetch_count: int = 1,
        arguments: dict[str, Any] | None = None,
    ) -> None:
        connection = await self._require_connection()
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=prefetch_count)
        q = await channel.declare_queue(queue, durable=True, arguments=arguments)
        await q.consume(handler)
