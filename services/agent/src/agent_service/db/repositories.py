from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from tsgs_common.schemas.generation import GenerationParams, GenerationResult

from agent_service.db import models

_TERMINAL_STATUSES = frozenset({"succeeded", "failed", "cancelled"})


def result_to_schema(row: models.GenerationResult) -> GenerationResult:
    return GenerationResult(
        test_cases=row.test_cases,
        summary=row.summary,
        auto_test_code=row.auto_test_code,
        test_framework=row.test_framework,
    )


class GenerationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        component_id: str,
        component_description: str,
        params: GenerationParams,
        initiator: str,
    ) -> models.GenerationRequest:
        request = models.GenerationRequest(
            component_id=component_id,
            component_description=component_description,
            params=params.model_dump(),
            initiator=initiator,
        )
        self._session.add(request)
        await self._session.flush()
        return request

    async def get_by_uuid(
        self, request_uuid: uuid.UUID
    ) -> models.GenerationRequest | None:
        result = await self._session.execute(
            select(models.GenerationRequest).where(
                models.GenerationRequest.request_uuid == request_uuid
            )
        )
        return result.scalar_one_or_none()

    async def set_status(
        self, request_id: int, status: str, finished: bool = False
    ) -> None:
        values: dict[str, Any] = {"status": status}
        if finished:
            values["finished_at"] = datetime.now(UTC)
        await self._session.execute(
            update(models.GenerationRequest)
            .where(models.GenerationRequest.id == request_id)
            .values(**values)
        )

    async def add_result(self, request_id: int, result: GenerationResult) -> None:
        row = models.GenerationResult(
            request_id=request_id,
            test_cases=[case.model_dump() for case in result.test_cases],
            summary=result.summary,
            auto_test_code=result.auto_test_code,
            test_framework=result.test_framework,
        )
        self._session.add(row)

    async def get_result(self, request_id: int) -> models.GenerationResult | None:
        result = await self._session.execute(
            select(models.GenerationResult).where(
                models.GenerationResult.request_id == request_id
            )
        )
        return result.scalar_one_or_none()

    async def add_iteration(
        self,
        request_id: int,
        idx: int,
        tool: str,
        tool_input: dict[str, Any],
        tool_output: dict[str, Any],
    ) -> None:
        row = models.AgentIteration(
            request_id=request_id,
            idx=idx,
            tool=tool,
            input=tool_input,
            output=tool_output,
        )
        self._session.add(row)


def is_terminal(status: str) -> bool:
    return status in _TERMINAL_STATUSES
