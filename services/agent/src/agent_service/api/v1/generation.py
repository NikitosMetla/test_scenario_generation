from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, cast

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from tsgs_common.auth import require_internal_api_key
from tsgs_common.errors import ServiceError
from tsgs_common.rabbitmq import RabbitMqBroker
from tsgs_common.schemas.generation import GenerationParams, GenerationResult
from tsgs_common.schemas.status import StatusKind

from agent_service.core.factory import get_status_publisher
from agent_service.db.repositories import (
    GenerationRepository,
    is_terminal,
    result_to_schema,
)
from agent_service.db.session import get_session
from agent_service.messages import (
    AGENT_EXCHANGE,
    GENERATE_ROUTING_KEY,
    GenerationMessage,
)
from agent_service.settings import get_settings

router = APIRouter(
    prefix="/api/v1/generation",
    tags=["generation"],
    dependencies=[Depends(require_internal_api_key)],
)


class GenerationRequestIn(BaseModel):
    component_id: str
    component_description: str
    params: GenerationParams = Field(default_factory=GenerationParams)
    initiator: str = "api"


class GenerationAccepted(BaseModel):
    request_id: uuid.UUID
    status: str
    status_url: str


class GenerationStatusOut(BaseModel):
    request_id: uuid.UUID
    component_id: str
    status: str
    created_at: datetime
    finished_at: datetime | None
    result: GenerationResult | None


class CancelResult(BaseModel):
    request_id: uuid.UUID
    status: str


def _broker(request: Request) -> RabbitMqBroker:
    return cast(RabbitMqBroker, request.app.state.broker)


def _status_url(request_uuid: uuid.UUID) -> str:
    base = get_settings().status_base_url.rstrip("/")
    return f"{base}/ws/subscribe?request_id={request_uuid}"


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=GenerationAccepted)
async def create_generation(
    request: Request,
    body: GenerationRequestIn,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> GenerationAccepted:
    repo = GenerationRepository(session)
    generation = await repo.create(
        component_id=body.component_id,
        component_description=body.component_description,
        params=body.params,
        initiator=body.initiator,
    )
    await session.commit()

    request_uuid = generation.request_uuid
    message = GenerationMessage(request_uuid=str(request_uuid))
    await _broker(request).publish(
        exchange=AGENT_EXCHANGE,
        routing_key=GENERATE_ROUTING_KEY,
        body=message.model_dump_json().encode(),
    )
    await get_status_publisher().publish(
        str(request_uuid), StatusKind.request_accepted, "Запрос принят.", 0.0
    )
    return GenerationAccepted(
        request_id=request_uuid,
        status="queued",
        status_url=_status_url(request_uuid),
    )


@router.get("/{request_id}", response_model=GenerationStatusOut)
async def get_generation(
    request_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> GenerationStatusOut:
    repo = GenerationRepository(session)
    generation = await repo.get_by_uuid(request_id)
    if generation is None:
        raise ServiceError(
            status=404, title="Not Found", detail="Generation request not found."
        )
    result_row = await repo.get_result(generation.id)
    result = result_to_schema(result_row) if result_row is not None else None
    return GenerationStatusOut(
        request_id=generation.request_uuid,
        component_id=generation.component_id,
        status=generation.status,
        created_at=generation.created_at,
        finished_at=generation.finished_at,
        result=result,
    )


@router.post("/{request_id}/cancel", response_model=CancelResult)
async def cancel_generation(
    request_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> CancelResult:
    repo = GenerationRepository(session)
    generation = await repo.get_by_uuid(request_id)
    if generation is None:
        raise ServiceError(
            status=404, title="Not Found", detail="Generation request not found."
        )
    if is_terminal(generation.status):
        raise ServiceError(
            status=409,
            title="Conflict",
            detail=f"Request already {generation.status}.",
        )
    await repo.set_status(generation.id, "cancelled", finished=True)
    await session.commit()
    return CancelResult(request_id=request_id, status="cancelled")
