from __future__ import annotations

import tsgs_common
from tsgs_common.schemas import GenerationParams, GenerationResult, StatusKind


def test_package_version() -> None:
    assert tsgs_common.__version__


def test_generation_defaults() -> None:
    params = GenerationParams()
    assert params.coverage == "all"
    assert params.max_test_cases == 20


def test_generation_result_optional_fields() -> None:
    result = GenerationResult(test_cases=[], summary="ok")
    assert result.auto_test_code is None
    assert result.test_framework is None


def test_status_kind_values() -> None:
    assert StatusKind.succeeded.value == "succeeded"
    assert StatusKind.request_accepted.value == "request_accepted"
