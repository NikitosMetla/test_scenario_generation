from __future__ import annotations

from collections.abc import Sequence
from typing import Any, cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from tsgs_common.correlation import get_request_id

PROBLEM_CONTENT_TYPE = "application/problem+json"


class ProblemDetail(BaseModel):
    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    request_id: str | None = None


class ServiceError(Exception):
    def __init__(
        self,
        status: int,
        title: str,
        detail: str | None = None,
        type: str = "about:blank",
    ) -> None:
        super().__init__(detail or title)
        self.status = status
        self.title = title
        self.detail = detail
        self.type = type


def _problem_response(problem: ProblemDetail) -> JSONResponse:
    return JSONResponse(
        status_code=problem.status,
        content=problem.model_dump(),
        media_type=PROBLEM_CONTENT_TYPE,
    )


def _format_validation_errors(errors: Sequence[Any]) -> str:
    parts: list[str] = []
    for err in errors:
        loc = ".".join(str(p) for p in err.get("loc", []))
        parts.append(f"{loc}: {err.get('msg', '')}")
    return "; ".join(parts)


async def service_error_handler(request: Request, exc: Exception) -> JSONResponse:
    err = cast(ServiceError, exc)
    problem = ProblemDetail(
        type=err.type,
        title=err.title,
        status=err.status,
        detail=err.detail,
        request_id=get_request_id(),
    )
    return _problem_response(problem)


async def http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    err = cast(StarletteHTTPException, exc)
    problem = ProblemDetail(
        title=str(err.detail),
        status=err.status_code,
        request_id=get_request_id(),
    )
    return _problem_response(problem)


async def validation_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    err = cast(RequestValidationError, exc)
    problem = ProblemDetail(
        title="Validation Error",
        status=422,
        detail=_format_validation_errors(err.errors()),
        request_id=get_request_id(),
    )
    return _problem_response(problem)


async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    problem = ProblemDetail(
        title="Internal Server Error",
        status=500,
        request_id=get_request_id(),
    )
    return _problem_response(problem)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ServiceError, service_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
