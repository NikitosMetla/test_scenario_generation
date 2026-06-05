from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError
from tsgs_common.schemas.generation import GenerationResult, Step, TestCase

_REPO_ROOT = Path(__file__).resolve().parents[3]
_EXAMPLE = _REPO_ROOT / "fixtures" / "example_test_case.json"
_AUTOTEST = _REPO_ROOT / "fixtures" / "example_autotest.py"


def _case(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "id": "TC-1",
        "title": "title",
        "preconditions": "pre",
        "steps": [{"action": "a", "expected": "e"}],
        "parameter_refs": ["p"],
        "regime": "nominal",
        "source_chunks": ["doc#1"],
    }
    base.update(overrides)
    return base


def test_valid_generation_result_parses() -> None:
    result = GenerationResult.model_validate(
        {"test_cases": [_case(regime="boundary")], "summary": "ok"}
    )
    assert len(result.test_cases) == 1
    assert result.test_cases[0].regime == "boundary"
    assert isinstance(result.test_cases[0].steps[0], Step)


def test_invalid_regime_rejected() -> None:
    with pytest.raises(ValidationError):
        TestCase.model_validate(_case(regime="catastrophic"))


def test_missing_required_field_rejected() -> None:
    payload = _case()
    del payload["preconditions"]
    with pytest.raises(ValidationError):
        TestCase.model_validate(payload)


def test_mode2_fields_default_to_none() -> None:
    result = GenerationResult.model_validate({"test_cases": [], "summary": "s"})
    assert result.auto_test_code is None
    assert result.test_framework is None


def test_mode2_result_round_trips_values() -> None:
    result = GenerationResult.model_validate(
        {
            "test_cases": [],
            "summary": "s",
            "auto_test_code": "def test_x(): assert True",
            "test_framework": "pytest",
        }
    )
    assert result.auto_test_code == "def test_x(): assert True"
    assert result.test_framework == "pytest"
    assert GenerationResult.model_validate(result.model_dump()) == result


def test_example_autotest_fixture_compiles() -> None:
    source = _AUTOTEST.read_text(encoding="utf-8")
    compile(source, str(_AUTOTEST), "exec")


def test_example_fixture_is_valid_generation_result() -> None:
    payload = json.loads(_EXAMPLE.read_text(encoding="utf-8"))
    result = GenerationResult.model_validate(payload)
    regimes = {case.regime for case in result.test_cases}
    assert regimes == {"nominal", "boundary", "emergency"}
    assert all(case.source_chunks for case in result.test_cases)
