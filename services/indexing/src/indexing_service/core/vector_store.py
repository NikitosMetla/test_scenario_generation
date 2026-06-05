from __future__ import annotations

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchAny,
    MatchValue,
    PointStruct,
    VectorParams,
)
from tsgs_common.schemas.knowledge import (
    RetrievedChunk,
    SearchFilters,
    VectorPoint,
)


def _build_filter(filters: SearchFilters | None) -> Filter | None:
    if filters is None:
        return None
    conditions: list[FieldCondition] = []
    if filters.doc_type:
        conditions.append(
            FieldCondition(key="doc_type", match=MatchValue(value=filters.doc_type))
        )
    if filters.parameter_refs:
        conditions.append(
            FieldCondition(
                key="parameter_refs",
                match=MatchAny(any=filters.parameter_refs),
            )
        )
    if not conditions:
        return None
    return Filter(must=conditions)


class VectorStore:
    def __init__(
        self,
        url: str,
        api_key: str | None,
        collection: str,
        dim: int,
    ) -> None:
        self._client = AsyncQdrantClient(url=url, api_key=api_key)
        self._collection = collection
        self._dim = dim

    async def ensure_collection(self) -> None:
        if await self._client.collection_exists(self._collection):
            return
        await self._client.create_collection(
            collection_name=self._collection,
            vectors_config=VectorParams(size=self._dim, distance=Distance.COSINE),
        )

    async def upsert(self, points: list[VectorPoint]) -> None:
        if not points:
            return
        await self._client.upsert(
            collection_name=self._collection,
            points=[
                PointStruct(id=point.id, vector=point.vector, payload=point.payload)
                for point in points
            ],
        )

    async def search(
        self,
        vector: list[float],
        top_k: int,
        filters: SearchFilters | None = None,
    ) -> list[RetrievedChunk]:
        result = await self._client.query_points(
            collection_name=self._collection,
            query=vector,
            limit=top_k,
            query_filter=_build_filter(filters),
            with_payload=True,
        )
        retrieved: list[RetrievedChunk] = []
        for point in result.points:
            payload = point.payload or {}
            retrieved.append(
                RetrievedChunk(
                    chunk_id=str(point.id),
                    document_id=payload.get("document_id", ""),
                    source_name=payload.get("source_name", ""),
                    chunk_index=payload.get("chunk_index", 0),
                    text=payload.get("text", ""),
                    source_page=payload.get("source_page"),
                    section_path=payload.get("section_path"),
                    doc_type=payload.get("doc_type"),
                    parameter_refs=payload.get("parameter_refs") or [],
                    score=point.score,
                )
            )
        return retrieved

    async def delete_by_document(self, document_id: str) -> None:
        await self._client.delete(
            collection_name=self._collection,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="document_id",
                        match=MatchValue(value=document_id),
                    )
                ]
            ),
        )
