from __future__ import annotations

from tsgs_common.schemas.generation import GenerationParams, GenerationResult

from rag_service.core.parser import ResponseParser
from rag_service.core.prompt_builder import PromptBuilder
from rag_service.core.reranker import Reranker
from rag_service.core.retriever import Retriever

_DEFAULT_TARGET_LANGUAGE = "java"
_DEFAULT_TEST_FRAMEWORK = "JUnit 5"


class RagPipeline:
    def __init__(
        self,
        retriever: Retriever,
        reranker: Reranker,
        prompt_builder: PromptBuilder,
        parser: ResponseParser,
        candidates: int,
        top_k: int,
    ) -> None:
        self._retriever = retriever
        self._reranker = reranker
        self._prompt_builder = prompt_builder
        self._parser = parser
        self._candidates = candidates
        self._top_k = top_k

    async def generate(
        self,
        component_id: str,
        component_description: str,
        params: GenerationParams,
    ) -> GenerationResult:
        mode = "auto_test" if params.source_manual_test else "test_cases"
        candidates = await self._retriever.retrieve(
            component_description, self._candidates
        )
        chunks = self._reranker.rerank(component_description, candidates, self._top_k)
        target_language = params.target_language or _DEFAULT_TARGET_LANGUAGE
        test_framework = params.test_framework or _DEFAULT_TEST_FRAMEWORK
        messages = self._prompt_builder.build(
            mode=mode,
            component_id=component_id,
            component_description=component_description,
            params=params,
            chunks=chunks,
            source_manual_test=params.source_manual_test,
            target_language=target_language,
            test_framework=test_framework,
        )
        result = await self._parser.generate(messages)
        if mode == "auto_test" and result.test_framework is None:
            result.test_framework = test_framework
        return result
