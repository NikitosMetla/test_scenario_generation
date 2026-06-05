from __future__ import annotations

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from tsgs_common.auth import require_internal_api_key
from tsgs_common.schemas.status import StatusEvent, StatusKind

from status_service.core.broker import get_broker
from status_service.db.repositories import StatusRepository, event_to_schema
from status_service.db.session import get_session

router = APIRouter(
    prefix="/api/v1",
    tags=["events"],
    dependencies=[Depends(require_internal_api_key)],
)


class EventIn(BaseModel):
    request_id: uuid.UUID
    kind: StatusKind
    message: str
    progress: float | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


@router.post("/events", status_code=status.HTTP_201_CREATED, response_model=StatusEvent)
async def post_event(
    body: EventIn,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> StatusEvent:
    repo = StatusRepository(session)
    row = await repo.add_event(
        request_id=body.request_id,
        kind=body.kind.value,
        message=body.message,
        progress=body.progress,
        payload=body.payload,
    )
    await repo.upsert_status(body.request_id, body.kind.value)
    await session.commit()
    event = event_to_schema(row)
    get_broker().publish(str(body.request_id), event)
    return event
