from __future__ import annotations

from pathlib import Path

from docx import Document
from tsgs_common.schemas.knowledge import LoadedFragment


class DocxLoader:
    def load(self, path: Path) -> list[LoadedFragment]:
        document = Document(str(path))
        parts = [p.text.strip() for p in document.paragraphs if p.text.strip()]
        text = "\n".join(parts).strip()
        if not text:
            return []
        return [LoadedFragment(text=text)]
