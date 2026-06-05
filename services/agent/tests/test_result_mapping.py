from __future__ import annotations

from typing import Any, cast

from sqlalchemy.ext.asyncio import AsyncSession
from tsgs_common.schemas.generation import GenerationResult, Step, TestCase

from agent_service.db import models
from agent_service.db.repositories import GenerationRepository, result_to_schema


class _CapturingSession:
    def __init__(self) -> None:
        self.added: list[Any] = []

    def add(self, obj: Any) -> None:
        self.added.append(obj)


def _test_case() -> TestCase:
    return TestCase(
        id="TC-1",
        title="t",
        preconditions="p",
        steps=[Step(action="a", expected="e")],
        parameter_refs=[],
        regime="nominal",
        source_chunks=["doc#1"],
    )


async def test_add_result_persists_mode2_fields() -> None:
    session = _CapturingSession()
    repo = GenerationRepository(cast(AsyncSession, session))
    result = GenerationResult(
        test_cases=[_test_case()],
        summary="ok",
        auto_test_code="def test_leak(): assert True",
        test_framework="pytest",
    )

    await repo.add_result(1, result)

    row = session.added[0]
    assert row.auto_test_code == "def test_leak(): assert True"
    assert row.test_framework == "pytest"
    assert row.summary == "ok"


def test_result_to_schema_round_trips_mode2_fields() -> None:
    row = models.GenerationResult(
        request_id=1,
        test_cases=[_test_case().model_dump()],
        summary="ok",
        auto_test_code="code",
        test_framework="pytest",
    )

    schema = result_to_schema(row)

    assert schema.auto_test_code == "code"
    assert schema.test_framework == "pytest"
    assert schema.test_cases[0].regime == "nominal"


def test_result_to_schema_mode1_fields_none() -> None:
    row = models.GenerationResult(
        request_id=1,
        test_cases=[],
        summary="ok",
        auto_test_code=None,
        test_framework=None,
    )

    schema = result_to_schema(row)

    assert schema.auto_test_code is None
    assert schema.test_framework is None
