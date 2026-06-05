from __future__ import annotations

from pydantic import BaseModel

AGENT_EXCHANGE = "tsgs.agent"
GENERATE_ROUTING_KEY = "generate"
GENERATION_QUEUE = "generation.jobs"


class GenerationMessage(BaseModel):
    request_uuid: str
