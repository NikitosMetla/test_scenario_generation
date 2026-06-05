from __future__ import annotations

from functools import lru_cache

from indexing_service.core.chunker import Chunker
from indexing_service.core.embedder import Embedder
from indexing_service.core.pipeline import IndexingPipeline
from indexing_service.core.search import SearchService
from indexing_service.core.vector_store import VectorStore
from indexing_service.settings import get_settings


@lru_cache
def get_vector_store() -> VectorStore:
    settings = get_settings()
    return VectorStore(
        url=settings.qdrant_url,
        api_key=settings.qdrant_api_key,
        collection=settings.qdrant_collection,
        dim=settings.embedding_dim,
    )


@lru_cache
def get_embedder() -> Embedder:
    settings = get_settings()
    return Embedder(
        base_url=settings.embedding_base_url,
        api_key=settings.embedding_api_key,
        model=settings.embedding_model,
        batch_size=settings.embedding_batch_size,
    )


@lru_cache
def get_chunker() -> Chunker:
    settings = get_settings()
    return Chunker(
        chunk_size=settings.rag_chunk_size,
        chunk_overlap=settings.rag_chunk_overlap,
    )


@lru_cache
def get_pipeline() -> IndexingPipeline:
    return IndexingPipeline(
        chunker=get_chunker(),
        embedder=get_embedder(),
        vector_store=get_vector_store(),
    )


@lru_cache
def get_search_service() -> SearchService:
    return SearchService(embedder=get_embedder(), vector_store=get_vector_store())
