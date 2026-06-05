from __future__ import annotations

import hashlib
import uuid
from types import SimpleNamespace
from typing import Any

from fastapi import Response

from indexing_service.api.v1 import documents as documents_module
from indexing_service.api.v1.documents import upload_document
from indexing_service.messages import INDEXING_EXCHANGE, INGEST_ROUTING_KEY

_CONTENT = b"pipeline monitoring normative content"


class FakeUpload:
    def __init__(self, content: bytes) -> None:
        self._content = content

    async def read(self) -> bytes:
        return self._content


class FakeSession:
    def __init__(self) -> None:
        self.commits = 0

    async def commit(self) -> None:
        self.commits += 1


class FakeBroker:
    def __init__(self) -> None:
        self.published: list[tuple[str, str]] = []

    async def publish(self, exchange: str, routing_key: str, body: bytes) -> None:
        self.published.append((exchange, routing_key))


def _request(broker: FakeBroker) -> Any:
    state = SimpleNamespace(broker=broker)
    return SimpleNamespace(app=SimpleNamespace(state=state))


async def test_duplicate_content_returns_existing_without_job(monkeypatch: Any) -> None:
    existing = SimpleNamespace(id=uuid.uuid4())

    class FakeDocumentRepository:
        def __init__(self, session: Any) -> None:
            pass

        async def get_by_sha(self, sha256: str) -> Any:
            return existing

    broker = FakeBroker()
    monkeypatch.setattr(documents_module, "DocumentRepository", FakeDocumentRepository)

    response = Response()
    result = await upload_document(
        request=_request(broker),
        response=response,
        file=FakeUpload(_CONTENT),
        doc_type="normative",
        source_name="doc.md",
        session=FakeSession(),
    )

    assert result.status == "duplicate"
    assert result.job_id is None
    assert result.document_id == existing.id
    assert response.status_code == 200
    assert broker.published == []


async def test_new_content_creates_job_and_publishes(monkeypatch: Any) -> None:
    seen: dict[str, str] = {}
    document = SimpleNamespace(id=uuid.uuid4())
    job = SimpleNamespace(id=uuid.uuid4())

    class FakeDocumentRepository:
        def __init__(self, session: Any) -> None:
            pass

        async def get_by_sha(self, sha256: str) -> Any:
            seen["sha"] = sha256
            return None

        async def create(
            self, source_name: str, doc_type: str, sha256: str, size_bytes: int
        ) -> Any:
            seen["size"] = str(size_bytes)
            return document

    class FakeIngestJobRepository:
        def __init__(self, session: Any) -> None:
            pass

        async def create(self, document_id: uuid.UUID) -> Any:
            return job

    async def _no_store(path: Any, content: bytes) -> None:
        return None

    broker = FakeBroker()
    monkeypatch.setattr(documents_module, "DocumentRepository", FakeDocumentRepository)
    monkeypatch.setattr(documents_module, "IngestJobRepository", FakeIngestJobRepository)
    monkeypatch.setattr(documents_module, "_store_file", _no_store)
    monkeypatch.setattr(
        documents_module, "get_settings", lambda: SimpleNamespace(uploads_dir="/tmp/up")
    )

    result = await upload_document(
        request=_request(broker),
        response=Response(),
        file=FakeUpload(_CONTENT),
        doc_type="normative",
        source_name="doc.md",
        session=FakeSession(),
    )

    assert result.status == "queued"
    assert result.job_id == job.id
    assert result.document_id == document.id
    assert seen["sha"] == hashlib.sha256(_CONTENT).hexdigest()
    assert seen["size"] == str(len(_CONTENT))
    assert broker.published == [(INDEXING_EXCHANGE, INGEST_ROUTING_KEY)]
