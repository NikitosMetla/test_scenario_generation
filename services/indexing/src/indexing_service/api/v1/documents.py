from __future__ import annotations

import asyncio
import hashlib
import uuid
from pathlib import Path
from typing import Annotated, cast

from fastapi import APIRouter, Depends, Form, Request, Response, UploadFile, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession
from tsgs_common.auth import require_internal_api_key
from tsgs_common.errors import ServiceError
from tsgs_common.rabbitmq import RabbitMqBroker

from indexing_service.core.factory import get_vector_store
from indexing_service.db.models import Document
from indexing_service.db.repositories import DocumentRepository, IngestJobRepository
from indexing_service.db.session import get_session
from indexing_service.messages import (
    INDEXING_EXCHANGE,
    INGEST_ROUTING_KEY,
    IngestMessage,
)
from indexing_service.settings import get_settings

router = APIRouter(
    prefix="/api/v1/documents",
    tags=["documents"],
    dependencies=[Depends(require_internal_api_key)],
)


class UploadResult(BaseModel):
    document_id: uuid.UUID
    job_id: uuid.UUID | None
    status: str


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_name: str
    doc_type: str
    sha256: str
    size_bytes: int
    is_actual: bool


def _broker(request: Request) -> RabbitMqBroker:
    return cast(RabbitMqBroker, request.app.state.broker)


async def _store_file(path: Path, content: bytes) -> None:
    def _write() -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    await asyncio.to_thread(_write)


async def _remove_file(path: Path) -> None:
    await asyncio.to_thread(lambda: path.unlink(missing_ok=True))


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=UploadResult)
async def upload_document(
    request: Request,
    response: Response,
    file: UploadFile,
    doc_type: Annotated[str, Form()],
    source_name: Annotated[str, Form()],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> UploadResult:
    content = await file.read()
    sha256 = hashlib.sha256(content).hexdigest()

    documents = DocumentRepository(session)
    existing = await documents.get_by_sha(sha256)
    if existing is not None:
        response.status_code = status.HTTP_200_OK
        return UploadResult(document_id=existing.id, job_id=None, status="duplicate")

    settings = get_settings()
    stored_path = Path(settings.uploads_dir) / sha256
    await _store_file(stored_path, content)

    jobs = IngestJobRepository(session)
    document = await documents.create(
        source_name=source_name,
        doc_type=doc_type,
        sha256=sha256,
        size_bytes=len(content),
    )
    job = await jobs.create(document_id=document.id)
    await session.commit()

    message = IngestMessage(
        document_id=str(document.id),
        job_id=str(job.id),
        sha256=sha256,
        source_name=source_name,
        doc_type=doc_type,
        stored_path=str(stored_path),
    )
    await _broker(request).publish(
        exchange=INDEXING_EXCHANGE,
        routing_key=INGEST_ROUTING_KEY,
        body=message.model_dump_json().encode(),
    )
    return UploadResult(document_id=document.id, job_id=job.id, status="queued")


@router.get("", response_model=list[DocumentOut])
async def list_documents(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[Document]:
    return await DocumentRepository(session).list_all()


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: uuid.UUID,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    documents = DocumentRepository(session)
    document = await documents.get(document_id)
    if document is None:
        raise ServiceError(status=404, title="Not Found", detail="Document not found.")
    sha256 = document.sha256
    document_id_str = str(document.id)
    await documents.delete(document)
    await session.commit()
    await _remove_file(Path(get_settings().uploads_dir) / sha256)
    await get_vector_store().delete_by_document(document_id_str)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
