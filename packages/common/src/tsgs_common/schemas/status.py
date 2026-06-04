from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class StatusKind(StrEnum):
    request_accepted = "request_accepted"
    planning = "planning"
    retrieval = "retrieval"
    llm_call = "llm_call"
    persisting = "persisting"
    succeeded = "succeeded"
    failed = "failed"


class StatusEvent(BaseModel):
    event_id: str
    request_id: str
    kind: StatusKind
    message: str
    progress: float | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    ts: datetime = Field(default_factory=lambda: datetime.now(UTC))


class StatusContext(BaseModel):
    request_id: str
    initiator: str | None = None
    total_steps: int | None = None
