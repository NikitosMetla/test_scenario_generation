from __future__ import annotations

import openai
from openai import AsyncOpenAI
from tsgs_common.errors import ServiceError
from tsgs_common.schemas.rag import ChatMessage


class LlmError(ServiceError):
    pass


class LlmClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float,
    ) -> None:
        self._client = AsyncOpenAI(base_url=base_url, api_key=api_key, timeout=timeout)
        self._model = model

    async def complete(self, messages: list[ChatMessage]) -> str:
        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": message.role, "content": message.content}
                    for message in messages
                ],
                response_format={"type": "json_object"},
            )
        except openai.APITimeoutError as exc:
            raise LlmError(
                status=504,
                title="LLM timeout",
                detail=f"LLM did not respond within the timeout: {exc}",
            ) from exc
        except openai.APIError as exc:
            raise LlmError(status=502, title="LLM error", detail=str(exc)) from exc
        content = response.choices[0].message.content
        if content is None:
            raise LlmError(
                status=502,
                title="LLM error",
                detail="LLM returned an empty completion.",
            )
        return content
