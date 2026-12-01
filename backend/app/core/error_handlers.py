"""Manejadores de errores y Respuesta_de_Error JSON (D7, Req 37, 38)."""

import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.application.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
)
from app.core.exceptions import ErrorCode
from app.domain.exceptions.errors import DomainError

logger = logging.getLogger("budgetly")

_BEARER = {"WWW-Authenticate": "Bearer"}
_INTERNAL_MESSAGE = "Ocurrió un error interno. Intente de nuevo más tarde."


def error_response(
    code: ErrorCode,
    message: str,
    status: int,
    details: list[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = {"code": code.value, "message": message, "details": details or []}
    return JSONResponse(status_code=status, content=body, headers=headers)


def _validation_details(exc: RequestValidationError) -> list[dict[str, str]]:
    details = []
    for error in exc.errors():
        location = [str(part) for part in error.get("loc", [])]
        details.append(
            {"field": ".".join(location), "message": error.get("msg", "")}
        )
    return details


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def _domain(request: Request, exc: DomainError) -> JSONResponse:
        return error_response(
            ErrorCode.BUSINESS_RULE_VIOLATION, exc.message, 400
        )

    @app.exception_handler(AuthenticationError)
    async def _auth(request: Request, exc: AuthenticationError) -> JSONResponse:
        return error_response(
            ErrorCode(exc.failure.value), exc.message, 401, headers=_BEARER
        )

    @app.exception_handler(AuthorizationError)
    async def _forbidden(request: Request, exc: AuthorizationError) -> JSONResponse:
        return error_response(ErrorCode.FORBIDDEN, exc.message, 403)

    @app.exception_handler(NotFoundError)
    async def _not_found(request: Request, exc: NotFoundError) -> JSONResponse:
        return error_response(ErrorCode.NOT_FOUND, exc.message, 404)

    @app.exception_handler(ConflictError)
    async def _conflict(request: Request, exc: ConflictError) -> JSONResponse:
        return error_response(ErrorCode.CONFLICT, exc.message, 409)

    @app.exception_handler(RequestValidationError)
    async def _validation(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return error_response(
            ErrorCode.VALIDATION_ERROR,
            "Los datos de la solicitud no son válidos.",
            422,
            details=jsonable_encoder(_validation_details(exc)),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 405:
            code, message = ErrorCode.METHOD_NOT_ALLOWED, "Método no permitido."
        else:
            code, message = ErrorCode.NOT_FOUND, "El recurso solicitado no existe."
        headers = dict(exc.headers) if exc.headers else None
        return error_response(code, message, exc.status_code, headers=headers)

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Error no controlado: %s", type(exc).__name__)
        return error_response(ErrorCode.INTERNAL_ERROR, _INTERNAL_MESSAGE, 500)
