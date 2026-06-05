from __future__ import annotations

from pydantic import BaseModel

INDEXING_EXCHANGE = "tsgs.indexing"
INGEST_ROUTING_KEY = "ingest"
INDEXING_QUEUE = "indexing.jobs"
INDEXING_DLX = "tsgs.indexing.dlx"
INDEXING_DLQ = "indexing.dlq"
INDEXING_QUEUE_ARGUMENTS: dict[str, str] = {"x-dead-letter-exchange": INDEXING_DLX}


class IngestMessage(BaseModel):
    document_id: str
    job_id: str
    sha256: str
    source_name: str
    doc_type: str
    stored_path: str
