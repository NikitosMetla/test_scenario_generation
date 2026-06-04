from __future__ import annotations

import httpx

from tsgs_common.auth import INTERNAL_API_KEY_HEADER
from tsgs_common.correlation import REQUEST_ID_HEADER, get_request_id


def make_client(
    base_url: str,
    internal_api_key: str,
    timeout: float = 30.0,
) -> httpx.AsyncClient:
    async def _inject_request_id(request: httpx.Request) -> None:
        request_id = get_request_id()
        if request_id and request_id != "-":
            request.headers[REQUEST_ID_HEADER] = request_id

    return httpx.AsyncClient(
        base_url=base_url,
        timeout=timeout,
        headers={INTERNAL_API_KEY_HEADER: internal_api_key},
        event_hooks={"request": [_inject_request_id]},
    )
