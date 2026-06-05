from __future__ import annotations

from functools import lru_cache

from tsgs_common.mcp.client import MCPClient

from rag_service.core.llm import LlmClient
from rag_service.core.parser import ResponseParser
from rag_service.core.pipeline import RagPipeline
from rag_service.core.prompt_builder import PromptBuilder
from rag_service.core.reranker import NoopReranker, Reranker
from rag_service.core.retriever import Retriever
from rag_service.settings import get_settings


@lru_cache
def get_mcp_client() -> MCPClient:
    settings = get_settings()
    return MCPClient(settings.indexing_mcp_url, settings.internal_api_key)


@lru_cache
def get_retriever() -> Retriever:
    return Retriever(get_mcp_client())


@lru_cache
def get_reranker() -> Reranker:
    return NoopReranker()


@lru_cache
def get_prompt_builder() -> PromptBuilder:
    return PromptBuilder()


@lru_cache
def get_llm() -> LlmClient:
    settings = get_settings()
    return LlmClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        timeout=settings.llm_timeout_s,
    )


@lru_cache
def get_parser() -> ResponseParser:
    return ResponseParser(get_llm(), get_settings().max_parse_retries)


@lru_cache
def get_pipeline() -> RagPipeline:
    settings = get_settings()
    return RagPipeline(
        retriever=get_retriever(),
        reranker=get_reranker(),
        prompt_builder=get_prompt_builder(),
        parser=get_parser(),
        candidates=settings.rag_candidates,
        top_k=settings.rag_top_k,
    )
