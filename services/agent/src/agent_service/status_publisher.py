from __future__ import annotations

from typing import Any

import httpx
from loguru import logger
from tsgs_common.http_client import make_client
from tsgs_common.schemas.status import StatusKind

_EVENTS_PATH = "/api/v1/events"


class StatusPublisher:
    def __init__(self, base_url: str, internal_api_key: str) -> None:
        self._base_url = base_url
        self._internal_api_key = internal_api_key

    async def publish(
        self,
        request_id: str,
        kind: StatusKind,
        message: str,
        progress: float | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        body = {
            "request_id": request_id,
            "kind": kind.value,
            "message": message,
            "progress": progress,
            "payload": payload or {},
        }
        try:
            async with make_client(self._base_url, self._internal_api_key) as client:
                response = await client.post(_EVENTS_PATH, json=body)
                response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.warning(
                "Status publish failed for {} ({}): {}", request_id, kind.value, exc
            )
