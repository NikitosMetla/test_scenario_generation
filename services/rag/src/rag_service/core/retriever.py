from __future__ import annotations

from typing import Any

from mcp.types import TextContent
from tsgs_common.errors import ServiceError
from tsgs_common.mcp.client import MCPClient
from tsgs_common.schemas.knowledge import Chunk, SearchFilters

_SEMANTIC_SEARCH = "semantic_search"


class Retriever:
    def __init__(self, client: MCPClient) -> None:
        self._client = client

    async def retrieve(
        self,
        query: str,
        top_k: int,
        filters: SearchFilters | None = None,
    ) -> list[Chunk]:
        arguments: dict[str, Any] = {"query": query, "top_k": top_k}
        if filters is not None:
            arguments["filters"] = filters.model_dump()
        result = await self._client.call_tool(_SEMANTIC_SEARCH, arguments)
        if result.isError:
            detail = None
            if result.content and isinstance(result.content[0], TextContent):
                detail = result.content[0].text
            raise ServiceError(status=502, title="Retrieval failed", detail=detail)
        items = (result.structuredContent or {}).get("result", [])
        return [Chunk.model_validate(item) for item in items]
