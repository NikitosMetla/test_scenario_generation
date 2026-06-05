from __future__ import annotations

import asyncio
from pathlib import Path

from tsgs_common.schemas.knowledge import VectorPoint

from indexing_service.core.chunker import Chunker
from indexing_service.core.embedder import Embedder
from indexing_service.core.loaders.base import get_loader
from indexing_service.core.vector_store import VectorStore
from indexing_service.messages import IngestMessage


class IndexingPipeline:
    def __init__(
        self,
        chunker: Chunker,
        embedder: Embedder,
        vector_store: VectorStore,
    ) -> None:
        self._chunker = chunker
        self._embedder = embedder
        self._vector_store = vector_store

    async def run(self, message: IngestMessage) -> int:
        loader = get_loader(message.source_name)
        fragments = await asyncio.to_thread(loader.load, Path(message.stored_path))
        chunks = self._chunker.split(
            fragments=fragments,
            document_id=message.document_id,
            source_name=message.source_name,
            doc_type=message.doc_type,
        )
        if not chunks:
            return 0
        vectors = await self._embedder.embed([chunk.text for chunk in chunks])
        points = [
            VectorPoint(
                id=chunk.chunk_id,
                vector=vector,
                payload=chunk.model_dump(exclude={"chunk_id"}),
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        await self._vector_store.upsert(points)
        return len(points)
