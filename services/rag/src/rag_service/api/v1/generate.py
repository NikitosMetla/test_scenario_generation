from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from tsgs_common.auth import require_internal_api_key
from tsgs_common.schemas.generation import GenerationParams, GenerationResult

from rag_service.core.factory import get_pipeline

router = APIRouter(
    prefix="/api/v1/generate",
    tags=["generate"],
    dependencies=[Depends(require_internal_api_key)],
)


class GenerateRequest(BaseModel):
    component_id: str
    component_description: str
    params: GenerationParams = Field(default_factory=GenerationParams)


@router.post("", response_model=GenerationResult)
async def generate(request: GenerateRequest) -> GenerationResult:
    return await get_pipeline().generate(
        request.component_id,
        request.component_description,
        request.params,
    )
