from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class Step(BaseModel):
    action: str
    expected: str


class TestCase(BaseModel):
    id: str
    title: str
    preconditions: str
    steps: list[Step]
    parameter_refs: list[str]
    regime: Literal["nominal", "boundary", "emergency"]
    source_chunks: list[str]


class GenerationParams(BaseModel):
    coverage: Literal["nominal", "boundary", "emergency", "all"] = "all"
    max_test_cases: int = 20
    language: str = "ru"
    extra_context: str | None = None
    source_manual_test: str | None = None
    target_language: str | None = None
    test_framework: str | None = None


class GenerationResult(BaseModel):
    test_cases: list[TestCase]
    summary: str
    auto_test_code: str | None = None
    test_framework: str | None = None
