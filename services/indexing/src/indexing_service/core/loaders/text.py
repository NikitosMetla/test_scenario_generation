from __future__ import annotations

from pathlib import Path

from tsgs_common.schemas.knowledge import LoadedFragment


class TextLoader:
    def load(self, path: Path) -> list[LoadedFragment]:
        text = path.read_text(encoding="utf-8", errors="ignore").strip()
        if not text:
            return []
        return [LoadedFragment(text=text)]
