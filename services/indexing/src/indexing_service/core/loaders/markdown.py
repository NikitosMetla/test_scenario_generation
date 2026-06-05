from __future__ import annotations

from pathlib import Path

from tsgs_common.schemas.knowledge import LoadedFragment


class MarkdownLoader:
    def load(self, path: Path) -> list[LoadedFragment]:
        raw = path.read_text(encoding="utf-8", errors="ignore")
        fragments: list[LoadedFragment] = []
        section: str | None = None
        buffer: list[str] = []
        for line in raw.splitlines():
            if line.startswith("#"):
                body = "\n".join(buffer).strip()
                if body:
                    fragments.append(LoadedFragment(text=body, section_path=section))
                buffer = []
                section = line.lstrip("#").strip() or None
            else:
                buffer.append(line)
        body = "\n".join(buffer).strip()
        if body:
            fragments.append(LoadedFragment(text=body, section_path=section))
        if not fragments:
            text = raw.strip()
            if text:
                fragments.append(LoadedFragment(text=text))
        return fragments
