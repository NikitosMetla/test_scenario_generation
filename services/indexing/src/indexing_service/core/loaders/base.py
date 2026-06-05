from __future__ import annotations

from pathlib import Path
from typing import Protocol

from tsgs_common.schemas.knowledge import LoadedFragment

from indexing_service.core.loaders.docx import DocxLoader
from indexing_service.core.loaders.markdown import MarkdownLoader
from indexing_service.core.loaders.pdf import PdfLoader
from indexing_service.core.loaders.text import TextLoader


class Loader(Protocol):
    def load(self, path: Path) -> list[LoadedFragment]: ...


class UnsupportedDocumentError(Exception):
    def __init__(self, suffix: str) -> None:
        super().__init__(f"Unsupported document type: {suffix or '<none>'}")
        self.suffix = suffix


_LOADERS: dict[str, Loader] = {
    ".pdf": PdfLoader(),
    ".docx": DocxLoader(),
    ".md": MarkdownLoader(),
    ".markdown": MarkdownLoader(),
    ".txt": TextLoader(),
}


def get_loader(source_name: str) -> Loader:
    suffix = Path(source_name).suffix.lower()
    loader = _LOADERS.get(suffix)
    if loader is None:
        raise UnsupportedDocumentError(suffix)
    return loader
