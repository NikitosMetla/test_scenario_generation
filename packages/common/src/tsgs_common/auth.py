from __future__ import annotations

import hmac

from fastapi import Header
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from tsgs_common.correlation import get_request_id
from tsgs_common.errors import PROBLEM_CONTENT_TYPE, ProblemDetail, ServiceError
from tsgs_common.settings import get_common_settings

INTERNAL_API_KEY_HEADER = "X-Internal-API-Key"


async def require_internal_api_key(
    x_internal_api_key: str | None = Header(default=None),
) -> None:
    expected = get_common_settings().internal_api_key
    if not x_internal_api_key or not hmac.compare_digest(x_internal_api_key, expected):
        raise ServiceError(
            status=401,
            title="Unauthorized",
            detail="Missing or invalid internal API key.",
        )


class InternalApiKeyMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers") or [])
        raw = headers.get(INTERNAL_API_KEY_HEADER.lower().encode())
        provided = raw.decode() if raw else ""
        expected = get_common_settings().internal_api_key
        if not provided or not hmac.compare_digest(provided, expected):
            problem = ProblemDetail(
                title="Unauthorized",
                status=401,
                detail="Missing or invalid internal API key.",
                request_id=get_request_id(),
            )
            response = JSONResponse(
                status_code=401,
                content=problem.model_dump(),
                media_type=PROBLEM_CONTENT_TYPE,
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)
