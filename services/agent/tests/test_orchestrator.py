from __future__ import annotations

import uuid
from types import SimpleNamespace
from typing import Any

from tsgs_common.schemas.generation import GenerationResult, Step, TestCase
from tsgs_common.schemas.status import StatusKind

from agent_service.core import orchestrator as orchestrator_module
from agent_service.core.orchestrator import Orchestrator


class _Begin:
    async def __aenter__(self) -> None:
        return None

    async def __aexit__(self, *exc: Any) -> bool:
        return False


class _Session:
    async def __aenter__(self) -> _Session:
        return self

    async def __aexit__(self, *exc: Any) -> bool:
        return False

    def begin(self) -> _Begin:
        return _Begin()


def _sessionmaker() -> _Session:
    return _Session()


class FakeRagTool:
    def __init__(self, result: GenerationResult) -> None:
        self._result = result
        self.calls: list[tuple[str, str]] = []

    async def generate(
        self, component_id: str, component_description: str, params: Any
    ) -> GenerationResult:
        self.calls.append((component_id, component_description))
        return self._result


class FakeStatusPublisher:
    def __init__(self) -> None:
        self.kinds: list[StatusKind] = []

    async def publish(
        self,
        request_id: str,
        kind: StatusKind,
        message: str,
        progress: float | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        self.kinds.append(kind)


class FakeRepo:
    request: Any = None
    statuses: list[tuple[str, bool]] = []
    iterations: list[tuple[int, str]] = []
    results: list[GenerationResult] = []

    @classmethod
    def reset(cls, request: Any) -> None:
        cls.request = request
        cls.statuses = []
        cls.iterations = []
        cls.results = []

    def __init__(self, session: Any) -> None:
        pass

    async def get_by_uuid(self, identifier: uuid.UUID) -> Any:
        return FakeRepo.request

    async def set_status(
        self, request_id: int, status: str, finished: bool = False
    ) -> None:
        FakeRepo.statuses.append((status, finished))

    async def add_iteration(
        self,
        request_id: int,
        idx: int,
        tool: str,
        tool_input: dict[str, Any],
        tool_output: dict[str, Any],
    ) -> None:
        FakeRepo.iterations.append((idx, tool))

    async def add_result(self, request_id: int, result: GenerationResult) -> None:
        FakeRepo.results.append(result)


def _test_case(regime: str) -> TestCase:
    return TestCase(
        id=f"TC-{regime}",
        title="t",
        preconditions="p",
        steps=[Step(action="a", expected="e")],
        parameter_refs=[],
        regime=regime,  # type: ignore[arg-type]
        source_chunks=["doc#1"],
    )


def _request(status: str) -> Any:
    return SimpleNamespace(
        id=1,
        status=status,
        component_id="comp",
        component_description="desc",
        params={},
    )


async def test_orchestrator_happy_path(monkeypatch: Any) -> None:
    result = GenerationResult(
        test_cases=[_test_case("nominal"), _test_case("boundary"), _test_case("emergency")],
        summary="ok",
    )
    rag = FakeRagTool(result)
    publisher = FakeStatusPublisher()
    FakeRepo.reset(_request("queued"))
    monkeypatch.setattr(orchestrator_module, "GenerationRepository", FakeRepo)

    orchestrator = Orchestrator(rag, publisher, _sessionmaker)
    await orchestrator.run(str(uuid.uuid4()))

    assert publisher.kinds == [
        StatusKind.planning,
        StatusKind.retrieval,
        StatusKind.llm_call,
        StatusKind.persisting,
        StatusKind.succeeded,
    ]
    assert rag.calls == [("comp", "desc")]
    assert FakeRepo.iterations == [(0, "generate_test_cases")]
    assert len(FakeRepo.results) == 1
    assert FakeRepo.results[0].summary == "ok"
    assert ("running", False) in FakeRepo.statuses
    assert ("succeeded", True) in FakeRepo.statuses


async def test_orchestrator_skips_cancelled(monkeypatch: Any) -> None:
    rag = FakeRagTool(GenerationResult(test_cases=[], summary="x"))
    publisher = FakeStatusPublisher()
    FakeRepo.reset(_request("cancelled"))
    monkeypatch.setattr(orchestrator_module, "GenerationRepository", FakeRepo)

    orchestrator = Orchestrator(rag, publisher, _sessionmaker)
    await orchestrator.run(str(uuid.uuid4()))

    assert rag.calls == []
    assert publisher.kinds == []
    assert FakeRepo.results == []
