from __future__ import annotations

from typing import Annotated

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field
from tsgs_common.schemas.knowledge import Chunk, SearchFilters

from indexing_service.core.factory import get_search_service

mcp = FastMCP(
    "indexing",
    stateless_http=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    ),
)
mcp.settings.streamable_http_path = "/"


@mcp.tool(
    description=(
        "Семантический поиск по базе знаний технической документации ПАК "
        "мониторинга трубопроводов. Возвращает ранжированные фрагменты с "
        "указанием источника и страницы."
    )
)
async def semantic_search(
    query: Annotated[
        str, Field(description="Поисковый запрос на естественном языке.")
    ],
    top_k: Annotated[int, Field(description="Сколько фрагментов вернуть.")] = 8,
    filters: Annotated[
        SearchFilters | None,
        Field(description="Опциональные фильтры по doc_type и parameter_refs."),
    ] = None,
) -> list[Chunk]:
    retrieved = await get_search_service().search(query, top_k, filters)
    return [Chunk(**chunk.model_dump(exclude={"score"})) for chunk in retrieved]
