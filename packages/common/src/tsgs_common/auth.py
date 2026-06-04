from __future__ import annotations

import hmac

from fastapi import Header

from tsgs_common.errors import ServiceError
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
