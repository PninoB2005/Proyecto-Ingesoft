"""Ruta que decodifica el cuerpo JSON con Decimal (DT7, Req 26.8, 37.5, 37.6)."""

import json
from collections.abc import Callable
from decimal import Decimal
from typing import Any

from fastapi import Request, Response
from fastapi.routing import APIRoute


class _InvalidBody:
    """Centinela de cuerpo inválido; falla la validación del esquema."""


_INVALID_BODY = _InvalidBody()


class AppRequest(Request):
    async def json(self) -> Any:
        if not hasattr(self, "_json"):
            body = await self.body()
            try:
                self._json = json.loads(body, parse_float=Decimal) if body else None
            except ValueError:
                self._json = _INVALID_BODY
        return self._json


class AppRoute(APIRoute):
    def get_route_handler(self) -> Callable[[Request], Any]:
        original = super().get_route_handler()

        async def custom_handler(request: Request) -> Response:
            return await original(AppRequest(request.scope, request.receive))

        return custom_handler
