from __future__ import annotations

from functools import lru_cache

from tsgs_common.mcp.client import MCPClient

from agent_service.core.orchestrator import Orchestrator
from agent_service.db.session import get_sessionmaker
from agent_service.settings import get_settings
from agent_service.status_publisher import StatusPublisher
from agent_service.tools.rag_tool import RagTool


@lru_cache
def get_mcp_client() -> MCPClient:
    settings = get_settings()
    return MCPClient(settings.rag_mcp_url, settings.internal_api_key)


@lru_cache
def get_rag_tool() -> RagTool:
    return RagTool(get_mcp_client())


@lru_cache
def get_status_publisher() -> StatusPublisher:
    settings = get_settings()
    return StatusPublisher(settings.status_base_url, settings.internal_api_key)


@lru_cache
def get_orchestrator() -> Orchestrator:
    return Orchestrator(
        rag_tool=get_rag_tool(),
        status_publisher=get_status_publisher(),
        sessionmaker=get_sessionmaker(),
    )
