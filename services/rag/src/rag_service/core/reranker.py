from __future__ import annotations

from abc import ABC, abstractmethod

from tsgs_common.schemas.knowledge import Chunk


class Reranker(ABC):
    @abstractmethod
    def rerank(self, query: str, chunks: list[Chunk], top_k: int) -> list[Chunk]: ...


class NoopReranker(Reranker):
    def rerank(self, query: str, chunks: list[Chunk], top_k: int) -> list[Chunk]:
        return chunks[:top_k]
