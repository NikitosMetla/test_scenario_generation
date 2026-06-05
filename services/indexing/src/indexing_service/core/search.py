from __future__ import annotations

from tsgs_common.schemas.knowledge import RetrievedChunk, SearchFilters

from indexing_service.core.embedder import Embedder
from indexing_service.core.vector_store import VectorStore


class SearchService:
    def __init__(self, embedder: Embedder, vector_store: VectorStore) -> None:
        self._embedder = embedder
        self._vector_store = vector_store

    async def search(
        self,
        query: str,
        top_k: int,
        filters: SearchFilters | None = None,
    ) -> list[RetrievedChunk]:
        vector = await self._embedder.embed_query(query)
        return await self._vector_store.search(vector, top_k, filters)
