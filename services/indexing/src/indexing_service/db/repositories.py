from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from indexing_service.db.models import Document, IngestJob


class DocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_sha(self, sha256: str) -> Document | None:
        result = await self._session.execute(
            select(Document).where(Document.sha256 == sha256)
        )
        return result.scalar_one_or_none()

    async def get(self, document_id: uuid.UUID) -> Document | None:
        return await self._session.get(Document, document_id)

    async def list_all(self) -> list[Document]:
        result = await self._session.execute(
            select(Document).order_by(Document.source_name)
        )
        return list(result.scalars().all())

    async def create(
        self, source_name: str, doc_type: str, sha256: str, size_bytes: int
    ) -> Document:
        document = Document(
            source_name=source_name,
            doc_type=doc_type,
            sha256=sha256,
            size_bytes=size_bytes,
        )
        self._session.add(document)
        await self._session.flush()
        return document

    async def mark_indexed(self, document: Document) -> None:
        document.indexed_at = datetime.now(UTC)

    async def delete(self, document: Document) -> None:
        await self._session.delete(document)


class IngestJobRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, document_id: uuid.UUID) -> IngestJob:
        job = IngestJob(document_id=document_id, status="queued")
        self._session.add(job)
        await self._session.flush()
        return job

    async def get(self, job_id: uuid.UUID) -> IngestJob | None:
        return await self._session.get(IngestJob, job_id)

    async def mark_running(self, job: IngestJob) -> None:
        job.status = "running"
        job.started_at = datetime.now(UTC)

    async def mark_succeeded(self, job: IngestJob) -> None:
        job.status = "succeeded"
        job.finished_at = datetime.now(UTC)

    async def mark_failed(self, job: IngestJob, error: str) -> None:
        job.status = "failed"
        job.error = error
        job.finished_at = datetime.now(UTC)
