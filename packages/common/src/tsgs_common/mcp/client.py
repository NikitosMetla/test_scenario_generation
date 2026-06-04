from __future__ import annotations

from typing import Any

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp.types import CallToolResult

from tsgs_common.auth import INTERNAL_API_KEY_HEADER
from tsgs_common.correlation import REQUEST_ID_HEADER, get_request_id


class MCPClient:
    def __init__(self, url: str, internal_api_key: str) -> None:
        self._url = url
        self._internal_api_key = internal_api_key

    def _headers(self) -> dict[str, str]:
        headers = {INTERNAL_API_KEY_HEADER: self._internal_api_key}
        request_id = get_request_id()
        if request_id and request_id != "-":
            headers[REQUEST_ID_HEADER] = request_id
        return headers

    async def call_tool(
        self, name: str, arguments: dict[str, Any]
    ) -> CallToolResult:
        async with streamablehttp_client(
            self._url, headers=self._headers()
        ) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                return await session.call_tool(name, arguments)
