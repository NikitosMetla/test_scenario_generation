from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession
from tsgs_common.auth import require_internal_api_key
from tsgs_common.errors import ServiceError

from indexing_service.db.models import IngestJob
from indexing_service.db.repositories import IngestJobRepository
from indexing_service.db.session import get_session

router = APIRouter(
    prefix="/api/v1/jobs",
    tags=["jobs"],
    dependencies=[Depends(require_internal_api_key)],
)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    document_id: uuid.UUID
    status: str
    error: str | None


@router.get("/{job_id}", response_model=JobOut)
async def get_job(
    job_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> IngestJob:
    job = await IngestJobRepository(session).get(job_id)
    if job is None:
        raise ServiceError(status=404, title="Not Found", detail="Job not found.")
    return job
