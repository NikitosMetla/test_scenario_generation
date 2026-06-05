from __future__ import annotations

from functools import lru_cache

from tsgs_common.settings import CommonSettings, PostgresSettings, RabbitMqSettings


class AgentSettings(CommonSettings, PostgresSettings, RabbitMqSettings):
    rag_mcp_url: str = "http://rag-service:8000/mcp"
    status_base_url: str = "http://status-service:8000"


@lru_cache
def get_settings() -> AgentSettings:
    return AgentSettings()
