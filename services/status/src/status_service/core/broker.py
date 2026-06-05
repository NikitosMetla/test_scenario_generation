from __future__ import annotations

import asyncio
from collections import defaultdict
from functools import lru_cache

from tsgs_common.schemas.status import StatusEvent


class StatusBroker:
    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[StatusEvent]]] = defaultdict(set)

    def subscribe(self, request_id: str) -> asyncio.Queue[StatusEvent]:
        queue: asyncio.Queue[StatusEvent] = asyncio.Queue()
        self._subscribers[request_id].add(queue)
        return queue

    def unsubscribe(self, request_id: str, queue: asyncio.Queue[StatusEvent]) -> None:
        subscribers = self._subscribers.get(request_id)
        if subscribers is None:
            return
        subscribers.discard(queue)
        if not subscribers:
            self._subscribers.pop(request_id, None)

    def publish(self, request_id: str, event: StatusEvent) -> None:
        for queue in list(self._subscribers.get(request_id, ())):
            queue.put_nowait(event)


@lru_cache
def get_broker() -> StatusBroker:
    return StatusBroker()
