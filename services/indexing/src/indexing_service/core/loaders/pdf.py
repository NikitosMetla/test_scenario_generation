from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader
from tsgs_common.schemas.knowledge import LoadedFragment


class PdfLoader:
    def load(self, path: Path) -> list[LoadedFragment]:
        reader = PdfReader(str(path))
        fragments: list[LoadedFragment] = []
        for index, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if not text:
                continue
            fragments.append(LoadedFragment(text=text, page=index))
        return fragments
