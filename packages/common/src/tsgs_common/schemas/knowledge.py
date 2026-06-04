from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class LoadedFragment(BaseModel):
    text: str
    page: int | None = None
    section_path: str | None = None


class Chunk(BaseModel):
    chunk_id: str
    document_id: str
    source_name: str
    chunk_index: int
    text: str
    source_page: int | None = None
    section_path: str | None = None
    doc_type: str | None = None
    parameter_refs: list[str] = Field(default_factory=list)


class VectorPoint(BaseModel):
    id: str
    vector: list[float]
    payload: dict[str, Any]


class RetrievedChunk(Chunk):
    score: float


class SearchFilters(BaseModel):
    doc_type: str | None = None
    parameter_refs: list[str] | None = None
