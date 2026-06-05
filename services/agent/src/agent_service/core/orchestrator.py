from __future__ import annotations

import uuid

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tsgs_common.schemas.generation import GenerationParams, GenerationResult
from tsgs_common.schemas.status import StatusKind

from agent_service.db.repositories import GenerationRepository
from agent_service.status_publisher import StatusPublisher
from agent_service.tools.rag_tool import RagTool

_TOOL_NAME = "generate_test_cases"


class Orchestrator:
    def __init__(
        self,
        rag_tool: RagTool,
        status_publisher: StatusPublisher,
        sessionmaker: async_sessionmaker[AsyncSession],
    ) -> None:
        self._rag_tool = rag_tool
        self._publisher = status_publisher
        self._sessionmaker = sessionmaker

    async def run(self, request_uuid: str) -> None:
        identifier = uuid.UUID(request_uuid)
        async with self._sessionmaker() as session:
            request = await GenerationRepository(session).get_by_uuid(identifier)
        if request is None:
            raise RuntimeError(f"Generation request {request_uuid} not found.")
        if request.status == "cancelled":
            logger.info("Request {} cancelled, skipping.", request_uuid)
            return

        request_id = request.id
        component_id = request.component_id
        component_description = request.component_description
        params = GenerationParams.model_validate(request.params)

        try:
            await self._set_status(request_id, "running")
            await self._publisher.publish(
                request_uuid, StatusKind.planning, "Планирование генерации.", 0.1
            )
            await self._publisher.publish(
                request_uuid,
                StatusKind.retrieval,
                "Извлечение релевантного контекста.",
                0.3,
            )
            await self._publisher.publish(
                request_uuid, StatusKind.llm_call, "Генерация тест-кейсов LLM.", 0.5
            )
            result = await self._rag_tool.generate(
                component_id, component_description, params
            )
            await self._record_iteration(
                request_id, component_id, component_description, params, result
            )
            await self._publisher.publish(
                request_uuid, StatusKind.persisting, "Сохранение результата.", 0.8
            )
            await self._persist_result(request_id, result)
            await self._publisher.publish(
                request_uuid,
                StatusKind.succeeded,
                "Генерация завершена.",
                1.0,
                {"test_cases": len(result.test_cases)},
            )
            logger.info(
                "Generation succeeded for {} ({} test cases).",
                request_uuid,
                len(result.test_cases),
            )
        except Exception as exc:
            logger.exception("Generation failed for {}.", request_uuid)
            await self._set_status(request_id, "failed", finished=True)
            await self._publisher.publish(request_uuid, StatusKind.failed, str(exc))
            raise

    async def _set_status(
        self, request_id: int, status: str, finished: bool = False
    ) -> None:
        async with self._sessionmaker() as session, session.begin():
            await GenerationRepository(session).set_status(
                request_id, status, finished=finished
            )

    async def _record_iteration(
        self,
        request_id: int,
        component_id: str,
        component_description: str,
        params: GenerationParams,
        result: GenerationResult,
    ) -> None:
        tool_input = {
            "component_id": component_id,
            "component_description": component_description,
            "params": params.model_dump(),
        }
        async with self._sessionmaker() as session, session.begin():
            await GenerationRepository(session).add_iteration(
                request_id=request_id,
                idx=0,
                tool=_TOOL_NAME,
                tool_input=tool_input,
                tool_output=result.model_dump(),
            )

    async def _persist_result(
        self, request_id: int, result: GenerationResult
    ) -> None:
        async with self._sessionmaker() as session, session.begin():
            repo = GenerationRepository(session)
            await repo.add_result(request_id, result)
            await repo.set_status(request_id, "succeeded", finished=True)
