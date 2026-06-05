from __future__ import annotations

from functools import lru_cache

from tsgs_common.settings import CommonSettings, LlmSettings


class RagSettings(CommonSettings, LlmSettings):
    rag_candidates: int = 30
    rag_top_k: int = 8
    indexing_mcp_url: str = "http://indexing-api:8000/mcp"
    reranker_enabled: bool = False
    reranker_model: str = "bge-reranker-v2-m3"
    reranker_base_url: str = ""


@lru_cache
def get_settings() -> RagSettings:
    return RagSettings()
