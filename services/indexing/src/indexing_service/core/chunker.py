from __future__ import annotations

import uuid

from langchain_text_splitters import RecursiveCharacterTextSplitter
from tsgs_common.schemas.knowledge import Chunk, LoadedFragment


class Chunker:
    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

    def split(
        self,
        fragments: list[LoadedFragment],
        document_id: str,
        source_name: str,
        doc_type: str | None,
    ) -> list[Chunk]:
        chunks: list[Chunk] = []
        index = 0
        for fragment in fragments:
            for raw in self._splitter.split_text(fragment.text):
                piece = raw.strip()
                if not piece:
                    continue
                chunk_id = str(
                    uuid.uuid5(uuid.NAMESPACE_URL, f"{document_id}:{index}")
                )
                chunks.append(
                    Chunk(
                        chunk_id=chunk_id,
                        document_id=document_id,
                        source_name=source_name,
                        chunk_index=index,
                        text=piece,
                        source_page=fragment.page,
                        section_path=fragment.section_path,
                        doc_type=doc_type,
                        parameter_refs=[],
                    )
                )
                index += 1
        return chunks
