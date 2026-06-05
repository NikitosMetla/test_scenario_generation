from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from tsgs_common.schemas.status import StatusEvent, StatusKind

from status_service.api.v1 import ws as ws_module
from status_service.api.v1.ws import subscribe
from status_service.core.broker import StatusBroker


class FakeWebSocket:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []
        self.closed: int | None = None
        self._disconnect = asyncio.Event()

    async def accept(self) -> None:
        return None

    async def send_json(self, data: dict[str, Any]) -> None:
        self.sent.append(data)

    async def receive(self) -> dict[str, str]:
        await self._disconnect.wait()
        return {"type": "websocket.disconnect"}

    async def close(self, code: int) -> None:
        self.closed = code

    def trigger_disconnect(self) -> None:
        self._disconnect.set()


class FakeSession:
    async def __aenter__(self) -> FakeSession:
        return self

    async def __aexit__(self, *exc: Any) -> bool:
        return False


def _fake_sessionmaker() -> Any:
    def maker() -> FakeSession:
        return FakeSession()

    return maker


class FakeRepo:
    rows: list[Any] = []
    captured: dict[str, Any] = {}

    def __init__(self, session: Any) -> None:
        pass

    async def last_events(self, request_id: uuid.UUID, limit: int) -> list[Any]:
        FakeRepo.captured["limit"] = limit
        return FakeRepo.rows


def _row(event_id: int, request_id: uuid.UUID) -> Any:
    return SimpleNamespace(
        id=event_id,
        request_id=request_id,
        kind="planning",
        message=f"replay-{event_id}",
        progress=None,
        payload={},
        ts=datetime(2026, 1, 1, 0, 0, event_id, tzinfo=UTC),
    )


def _event(event_id: str, request_id: uuid.UUID) -> StatusEvent:
    return StatusEvent(
        event_id=event_id,
        request_id=str(request_id),
        kind=StatusKind.llm_call,
        message="live",
        progress=0.5,
        payload={},
        ts=datetime(2026, 1, 1, 0, 1, 0, tzinfo=UTC),
    )


async def test_ws_replay_then_live_dedup(monkeypatch: Any) -> None:
    rid = uuid.uuid4()
    broker = StatusBroker()
    FakeRepo.rows = [_row(3, rid), _row(2, rid), _row(1, rid)]
    FakeRepo.captured = {}
    monkeypatch.setattr(ws_module, "get_broker", lambda: broker)
    monkeypatch.setattr(ws_module, "StatusRepository", FakeRepo)
    monkeypatch.setattr(ws_module, "get_sessionmaker", _fake_sessionmaker)
    monkeypatch.setattr(
        ws_module, "get_settings", lambda: SimpleNamespace(ws_replay_limit=50)
    )
    monkeypatch.setattr(
        ws_module,
        "get_common_settings",
        lambda: SimpleNamespace(internal_api_key="k"),
    )

    socket = FakeWebSocket()
    task = asyncio.create_task(subscribe(socket, request_id=rid, token="k"))
    await asyncio.sleep(0.05)
    broker.publish(str(rid), _event("2", rid))
    broker.publish(str(rid), _event("4", rid))
    await asyncio.sleep(0.05)
    socket.trigger_disconnect()
    await asyncio.wait_for(task, timeout=2.0)

    assert [event["event_id"] for event in socket.sent] == ["1", "2", "3", "4"]
    assert FakeRepo.captured["limit"] == 50


async def test_ws_invalid_token_closes_4401(monkeypatch: Any) -> None:
    monkeypatch.setattr(
        ws_module,
        "get_common_settings",
        lambda: SimpleNamespace(internal_api_key="k"),
    )
    socket = FakeWebSocket()
    await subscribe(socket, request_id=uuid.uuid4(), token="wrong")
    assert socket.closed == 4401


def test_broker_publishes_only_to_subscribers() -> None:
    broker = StatusBroker()
    rid = "request"
    queue = broker.subscribe(rid)
    event = _event("1", uuid.uuid4())
    broker.publish(rid, event)
    assert queue.get_nowait() is event
    broker.unsubscribe(rid, queue)
    broker.publish(rid, event)
    assert queue.empty()
