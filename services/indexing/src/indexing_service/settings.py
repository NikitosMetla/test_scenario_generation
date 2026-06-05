from __future__ import annotations

from functools import lru_cache

from tsgs_common.settings import (
    CommonSettings,
    EmbeddingSettings,
    PostgresSettings,
    QdrantSettings,
    RabbitMqSettings,
)


class IndexingSettings(
    CommonSettings,
    PostgresSettings,
    RabbitMqSettings,
    QdrantSettings,
    EmbeddingSettings,
):
    uploads_dir: str = "/var/tsgs/uploads"
    qdrant_collection: str = "knowledge"
    rag_chunk_size: int = 1000
    rag_chunk_overlap: int = 150


@lru_cache
def get_settings() -> IndexingSettings:
    return IndexingSettings()
