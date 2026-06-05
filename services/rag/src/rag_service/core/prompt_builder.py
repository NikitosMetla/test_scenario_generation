from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from tsgs_common.schemas.generation import GenerationParams
from tsgs_common.schemas.knowledge import Chunk
from tsgs_common.schemas.rag import ChatMessage

_PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
_SYSTEM_TEMPLATE = "system.md"
_GENERATION_TEMPLATE = "generation.md"
_AUTO_TEST_TEMPLATE = "auto_test.md"


class PromptBuilder:
    def __init__(self, templates_dir: Path = _PROMPTS_DIR) -> None:
        self._env = Environment(
            loader=FileSystemLoader(str(templates_dir)),
            trim_blocks=True,
            lstrip_blocks=True,
            undefined=StrictUndefined,
            autoescape=False,
        )

    def build(
        self,
        *,
        mode: str,
        component_id: str,
        component_description: str,
        params: GenerationParams,
        chunks: list[Chunk],
        source_manual_test: str | None,
        target_language: str,
        test_framework: str,
    ) -> list[ChatMessage]:
        system = self._env.get_template(_SYSTEM_TEMPLATE).render(params=params)
        template_name = (
            _AUTO_TEST_TEMPLATE if mode == "auto_test" else _GENERATION_TEMPLATE
        )
        user = self._env.get_template(template_name).render(
            component_id=component_id,
            component_description=component_description,
            params=params,
            chunks=chunks,
            source_manual_test=source_manual_test,
            target_language=target_language,
            test_framework=test_framework,
        )
        return [
            ChatMessage(role="system", content=system),
            ChatMessage(role="user", content=user),
        ]
