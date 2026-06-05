from __future__ import annotations

from typing import Annotated

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field
from tsgs_common.schemas.generation import GenerationParams, GenerationResult

from rag_service.core.factory import get_pipeline

mcp = FastMCP(
    "rag",
    stateless_http=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    ),
)
mcp.settings.streamable_http_path = "/"


@mcp.tool(
    description=(
        "Генерация тестовых сценариев для программного компонента ПАК "
        "мониторинга трубопроводов методом RAG. По описанию компонента "
        "возвращает структурированный набор тест-кейсов; при наличии "
        "params.source_manual_test конвертирует ручной тест в исполняемый "
        "автотест (auto_test_code)."
    )
)
async def generate_test_cases(
    component_id: Annotated[
        str, Field(description="Идентификатор программного компонента.")
    ],
    component_description: Annotated[
        str,
        Field(
            description=(
                "Описание компонента: назначение, входы/выходы, "
                "контролируемые параметры."
            )
        ),
    ],
    params: Annotated[
        GenerationParams,
        Field(
            description=(
                "Параметры генерации: coverage, max_test_cases, language; "
                "для режима автотеста — source_manual_test, target_language, "
                "test_framework."
            )
        ),
    ],
) -> GenerationResult:
    return await get_pipeline().generate(component_id, component_description, params)
