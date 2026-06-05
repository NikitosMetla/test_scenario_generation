from __future__ import annotations

from typing import Any

from tsgs_common.schemas.generation import GenerationParams, GenerationResult
from tsgs_common.schemas.rag import ChatMessage

from rag_service.core.pipeline import RagPipeline


class FakeRetriever:
    async def retrieve(self, query: str, top_k: int) -> list[Any]:
        return []


class FakeReranker:
    def rerank(self, query: str, chunks: list[Any], top_k: int) -> list[Any]:
        return chunks


class FakePromptBuilder:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def build(self, **kwargs: Any) -> list[ChatMessage]:
        self.calls.append(kwargs)
        return [ChatMessage(role="user", content="prompt")]


class FakeParser:
    def __init__(self, result: GenerationResult) -> None:
        self._result = result
        self.messages: list[ChatMessage] | None = None

    async def generate(self, messages: list[ChatMessage]) -> GenerationResult:
        self.messages = messages
        return self._result


def _pipeline(builder: FakePromptBuilder, parser: FakeParser) -> RagPipeline:
    return RagPipeline(
        retriever=FakeRetriever(),
        reranker=FakeReranker(),
        prompt_builder=builder,
        parser=parser,
        candidates=30,
        top_k=8,
    )


async def test_mode1_selected_without_manual_test() -> None:
    builder = FakePromptBuilder()
    parser = FakeParser(GenerationResult(test_cases=[], summary="s"))
    pipeline = _pipeline(builder, parser)

    await pipeline.generate("comp", "desc", GenerationParams())

    assert builder.calls[0]["mode"] == "test_cases"


async def test_mode2_selected_with_default_java_junit() -> None:
    builder = FakePromptBuilder()
    parser = FakeParser(
        GenerationResult(
            test_cases=[], summary="s", auto_test_code="x", test_framework="JUnit 5"
        )
    )
    pipeline = _pipeline(builder, parser)

    await pipeline.generate(
        "comp", "desc", GenerationParams(source_manual_test="manual steps")
    )

    call = builder.calls[0]
    assert call["mode"] == "auto_test"
    assert call["target_language"] == "java"
    assert call["test_framework"] == "JUnit 5"


async def test_mode2_passes_python_pytest_through() -> None:
    builder = FakePromptBuilder()
    parser = FakeParser(
        GenerationResult(
            test_cases=[], summary="s", auto_test_code="x", test_framework="pytest"
        )
    )
    pipeline = _pipeline(builder, parser)

    params = GenerationParams(
        source_manual_test="m", target_language="python", test_framework="pytest"
    )
    await pipeline.generate("comp", "desc", params)

    call = builder.calls[0]
    assert call["target_language"] == "python"
    assert call["test_framework"] == "pytest"


async def test_mode2_backfills_framework_when_llm_omits() -> None:
    builder = FakePromptBuilder()
    parser = FakeParser(
        GenerationResult(
            test_cases=[], summary="s", auto_test_code="code", test_framework=None
        )
    )
    pipeline = _pipeline(builder, parser)

    params = GenerationParams(
        source_manual_test="m", target_language="python", test_framework="pytest"
    )
    result = await pipeline.generate("comp", "desc", params)

    assert result.test_framework == "pytest"


async def test_mode1_does_not_backfill_framework() -> None:
    builder = FakePromptBuilder()
    parser = FakeParser(GenerationResult(test_cases=[], summary="s"))
    pipeline = _pipeline(builder, parser)

    result = await pipeline.generate("comp", "desc", GenerationParams())

    assert result.test_framework is None
