from __future__ import annotations

import asyncio
import hmac
import uuid

from fastapi import APIRouter, WebSocket
from tsgs_common.schemas.status import StatusEvent
from tsgs_common.settings import get_common_settings

from status_service.core.broker import get_broker
from status_service.db.repositories import StatusRepository, event_to_schema
from status_service.db.session import get_sessionmaker
from status_service.settings import get_settings

router = APIRouter()


def _token_valid(token: str) -> bool:
    expected = get_common_settings().internal_api_key
    return bool(token) and hmac.compare_digest(token, expected)


async def _wait_disconnect(websocket: WebSocket) -> None:
    while True:
        message = await websocket.receive()
        if message["type"] == "websocket.disconnect":
            return


async def _stream_live(
    websocket: WebSocket, queue: asyncio.Queue[StatusEvent], last_id: int
) -> None:
    while True:
        event = await queue.get()
        if int(event.event_id) <= last_id:
            continue
        await websocket.send_json(event.model_dump(mode="json"))


@router.websocket("/ws/subscribe")
async def subscribe(websocket: WebSocket, request_id: uuid.UUID, token: str) -> None:
    await websocket.accept()
    if not _token_valid(token):
        await websocket.close(code=4401)
        return
    broker = get_broker()
    queue = broker.subscribe(str(request_id))
    try:
        async with get_sessionmaker()() as session:
            rows = await StatusRepository(session).last_events(
                request_id, get_settings().ws_replay_limit
            )
        last_id = rows[0].id if rows else 0
        for row in reversed(rows):
            await websocket.send_json(event_to_schema(row).model_dump(mode="json"))
        live = asyncio.create_task(_stream_live(websocket, queue, last_id))
        waiter = asyncio.create_task(_wait_disconnect(websocket))
        try:
            await asyncio.wait({live, waiter}, return_when=asyncio.FIRST_COMPLETED)
        finally:
            live.cancel()
            waiter.cancel()
            await asyncio.gather(live, waiter, return_exceptions=True)
    finally:
        broker.unsubscribe(str(request_id), queue)
