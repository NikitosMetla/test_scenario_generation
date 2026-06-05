from __future__ import annotations

import pytest
from tsgs_common.schemas.rag import ChatMessage

from rag_service.core.llm import LlmError
from rag_service.core.parser import ResponseParser

_VALID = '{"test_cases": [], "summary": "ok"}'
_INVALID = "this is not valid json"


class FakeLlm:
    def __init__(self, responses: list[str]) -> None:
        self._responses = responses
        self.calls: list[list[ChatMessage]] = []

    async def complete(self, messages: list[ChatMessage]) -> str:
        self.calls.append(list(messages))
        return self._responses[len(self.calls) - 1]


def _messages() -> list[ChatMessage]:
    return [
        ChatMessage(role="system", content="sys"),
        ChatMessage(role="user", content="usr"),
    ]


@pytest.mark.asyncio
async def test_parser_returns_on_first_valid_response() -> None:
    llm = FakeLlm([_VALID])
    parser = ResponseParser(llm, max_retries=2)
    result = await parser.generate(_messages())
    assert result.summary == "ok"
    assert len(llm.calls) == 1


@pytest.mark.asyncio
async def test_parser_retries_with_feedback_then_succeeds() -> None:
    llm = FakeLlm([_INVALID, _VALID])
    parser = ResponseParser(llm, max_retries=2)
    result = await parser.generate(_messages())
    assert result.summary == "ok"
    assert len(llm.calls) == 2
    assert len(llm.calls[1]) == 4
    assert llm.calls[1][2].role == "assistant"
    assert llm.calls[1][2].content == _INVALID
    assert llm.calls[1][3].role == "user"


@pytest.mark.asyncio
async def test_parser_raises_after_exhausting_retries() -> None:
    llm = FakeLlm([_INVALID, _INVALID, _INVALID])
    parser = ResponseParser(llm, max_retries=2)
    with pytest.raises(LlmError):
        await parser.generate(_messages())
    assert len(llm.calls) == 3
