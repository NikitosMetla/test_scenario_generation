from __future__ import annotations

from pydantic import ValidationError
from tsgs_common.schemas.generation import GenerationResult
from tsgs_common.schemas.rag import ChatMessage

from rag_service.core.llm import LlmClient, LlmError

_RETRY_FEEDBACK = (
    "Предыдущий ответ не прошёл валидацию схемы GenerationResult: {error}. "
    "Верни строго один JSON-объект по схеме, без пояснений и без markdown."
)


class ResponseParser:
    def __init__(self, llm: LlmClient, max_retries: int) -> None:
        self._llm = llm
        self._max_retries = max_retries

    async def generate(self, messages: list[ChatMessage]) -> GenerationResult:
        history = list(messages)
        last_error = ""
        for _ in range(self._max_retries + 1):
            raw = await self._llm.complete(history)
            try:
                return GenerationResult.model_validate_json(raw)
            except ValidationError as exc:
                last_error = str(exc)
                history.append(ChatMessage(role="assistant", content=raw))
                history.append(
                    ChatMessage(
                        role="user",
                        content=_RETRY_FEEDBACK.format(error=last_error),
                    )
                )
        raise LlmError(
            status=502,
            title="LLM produced invalid output",
            detail=(
                "Failed to parse a valid GenerationResult after "
                f"{self._max_retries + 1} attempts: {last_error}"
            ),
        )
