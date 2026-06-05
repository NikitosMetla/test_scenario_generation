from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from tsgs_common.auth import require_internal_api_key
from tsgs_common.schemas.knowledge import RetrievedChunk, SearchFilters

from indexing_service.core.factory import get_search_service

router = APIRouter(
    prefix="/api/v1/search",
    tags=["search"],
    dependencies=[Depends(require_internal_api_key)],
)


@router.get("", response_model=list[RetrievedChunk])
async def search(
    query: Annotated[str, Query(min_length=1)],
    top_k: Annotated[int, Query(ge=1, le=50)] = 8,
    doc_type: Annotated[str | None, Query()] = None,
) -> list[RetrievedChunk]:
    filters = SearchFilters(doc_type=doc_type) if doc_type else None
    return await get_search_service().search(query, top_k, filters)
