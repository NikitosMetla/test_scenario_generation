from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from tsgs_common.schemas.status import StatusEvent, StatusKind

from status_service.db import models


def event_to_schema(row: models.StatusEvent) -> StatusEvent:
    return StatusEvent(
        event_id=str(row.id),
        request_id=str(row.request_id),
        kind=StatusKind(row.kind),
        message=row.message,
        progress=row.progress,
        payload=row.payload,
        ts=row.ts,
    )


class StatusRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_event(
        self,
        request_id: uuid.UUID,
        kind: str,
        message: str,
        progress: float | None,
        payload: dict[str, Any],
    ) -> models.StatusEvent:
        event = models.StatusEvent(
            request_id=request_id,
            kind=kind,
            message=message,
            progress=progress,
            payload=payload,
        )
        self._session.add(event)
        await self._session.flush()
        return event

    async def upsert_status(self, request_id: uuid.UUID, kind: str) -> None:
        stmt = insert(models.OperationStatus).values(
            request_id=request_id, current_kind=kind
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=[models.OperationStatus.request_id],
            set_={"current_kind": kind, "updated_at": func.now()},
        )
        await self._session.execute(stmt)

    async def last_events(
        self, request_id: uuid.UUID, limit: int
    ) -> list[models.StatusEvent]:
        result = await self._session.execute(
            select(models.StatusEvent)
            .where(models.StatusEvent.request_id == request_id)
            .order_by(models.StatusEvent.ts.desc(), models.StatusEvent.id.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
