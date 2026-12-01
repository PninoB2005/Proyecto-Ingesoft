"""CORS con Respuesta_de_Error JSON en la verificación previa (DT11, Req 24)."""

from starlette.datastructures import Headers
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import Response
from starlette.types import ASGIApp

from app.core.error_handlers import error_response
from app.core.exceptions import ErrorCode

_ALLOW_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
_ALLOW_HEADERS = ["Authorization", "Content-Type"]


class JsonCORSMiddleware(CORSMiddleware):
    def preflight_response(self, request_headers: Headers) -> Response:
        response = super().preflight_response(request_headers)
        if response.status_code == 400:
            cors_headers = {
                key: value
                for key, value in response.headers.items()
                if key.lower().startswith("access-control-")
            }
            return error_response(
                ErrorCode.VALIDATION_ERROR,
                "La verificación previa de CORS fue rechazada.",
                400,
                headers=cors_headers,
            )
        return response


def add_cors(app: ASGIApp, origins: list[str]) -> None:
    app.add_middleware(
        JsonCORSMiddleware,
        allow_origins=origins,
        allow_methods=_ALLOW_METHODS,
        allow_headers=_ALLOW_HEADERS,
    )
