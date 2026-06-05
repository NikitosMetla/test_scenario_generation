from __future__ import annotations

from typing import Any

from mcp.types import TextContent
from tsgs_common.errors import ServiceError
from tsgs_common.mcp.client import MCPClient
from tsgs_common.schemas.generation import GenerationParams, GenerationResult

_GENERATE_TEST_CASES = "generate_test_cases"


class RagTool:
    def __init__(self, client: MCPClient) -> None:
        self._client = client

    async def generate(
        self,
        component_id: str,
        component_description: str,
        params: GenerationParams,
    ) -> GenerationResult:
        arguments: dict[str, Any] = {
            "component_id": component_id,
            "component_description": component_description,
            "params": params.model_dump(),
        }
        result = await self._client.call_tool(_GENERATE_TEST_CASES, arguments)
        if result.isError:
            detail = None
            if result.content and isinstance(result.content[0], TextContent):
                detail = result.content[0].text
            raise ServiceError(status=502, title="Generation failed", detail=detail)
        return GenerationResult.model_validate(result.structuredContent or {})
