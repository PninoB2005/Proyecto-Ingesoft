"""Puertos de la capa de aplicación.

Los Casos_de_Uso dependen de estas abstracciones y no de bibliotecas
concretas (Req 40.4, 40.5). Los adaptadores viven en ``app.core.security``
(hash y token) y en ``app.infrastructure`` (reloj y Unit of Work), de modo que
la aplicación no importa pwdlib, PyJWT ni SQLAlchemy (Req 39.3).

Este módulo solo usa la biblioteca estándar.
"""

from datetime import date, datetime
from typing import Protocol


class PasswordHasher(Protocol):
    """Calcula y verifica el hash de una contraseña (Req 19)."""

    def hash(self, password: str) -> str:
        """Devuelve el hash Argon2id de ``password`` (Req 19.1, 19.2)."""
        ...

    def verify(self, password: str, password_hash: str) -> bool:
        """Indica si ``password`` corresponde a ``password_hash`` (Req 19.4, 19.5)."""
        ...


class TokenService(Protocol):
    """Emite y decodifica el Token_de_Acceso (Req 21)."""

    def issue(self, user_id: int) -> str:
        """Firma un token con los claims ``sub``, ``iat`` y ``exp`` (Req 21.2, 21.3)."""
        ...

    def decode(self, token: str) -> int:
        """Devuelve el Identificador del Usuario o lanza ``TokenError`` (Req 21.4, 21.5)."""
        ...


class Clock(Protocol):
    """Fuente del instante y de la Fecha_Actual en UTC (D8)."""

    def now(self) -> datetime:
        """Devuelve el instante actual en UTC con ``tzinfo``."""
        ...

    def today(self) -> date:
        """Devuelve la Fecha_Actual en UTC (Req 32.3, D8)."""
        ...


class UnitOfWork(Protocol):
    """Confirma los cambios de la solicitud en curso (DT5, Req 41.3)."""

    def commit(self) -> None:
        """Confirma la transacción de la sesión."""
        ...

    def flush(self) -> None:
        """Envía los cambios pendientes sin confirmarlos."""
        ...
