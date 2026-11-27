"""Dobles de prueba de los puertos de aplicación (Req 32.5, 40.7, 46.1).

Cumplen los ``Protocol`` de ``app.application.ports`` sin bibliotecas
externas, de modo que las pruebas de Casos_de_Uso no necesitan Argon2, JWT ni
Base_de_Datos:

- ``FixedClock(today)``: Fecha_Actual fija; ``now()`` es esa fecha a las
  12:00 UTC (DT4).
- ``FakePasswordHasher``: ``hash`` devuelve ``"fake$"`` más el SHA-256 de la
  contraseña y ``verify`` lo compara.
- ``FakeTokenService``: ``issue(user_id)`` devuelve ``"token-<id>"`` y
  ``decode`` lo interpreta o lanza ``TokenError``.
- ``FakeUnitOfWork``: cuenta las llamadas a ``commit`` y ``flush``.

Ningún doble importa SQLAlchemy ni FastAPI.
"""

import hashlib
from datetime import date, datetime, timezone

from app.application.exceptions import TokenError

_HASH_PREFIX = "fake$"
_TOKEN_PREFIX = "token-"


class FixedClock:
    """Reloj fijo: ``today()`` devuelve ``today`` y ``now()`` ese día a las 12:00 UTC."""

    def __init__(self, today: date) -> None:
        if not isinstance(today, date) or isinstance(today, datetime):
            raise TypeError("FixedClock necesita una fecha de calendario sin hora.")
        self._today = today

    def now(self) -> datetime:
        """Devuelve la Fecha_Actual fija a las 12:00 UTC, con ``tzinfo``."""
        return datetime(
            self._today.year, self._today.month, self._today.day, 12, 0,
            tzinfo=timezone.utc,
        )

    def today(self) -> date:
        """Devuelve la Fecha_Actual fija."""
        return self._today


class FakePasswordHasher:
    """Hash determinista ``fake$<sha256>``; no es seguro, solo para pruebas."""

    @staticmethod
    def _digest(password: str) -> str:
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def hash(self, password: str) -> str:
        """Devuelve ``"fake$"`` más el SHA-256 hexadecimal de ``password``."""
        return _HASH_PREFIX + self._digest(password)

    def verify(self, password: str, password_hash: str) -> bool:
        """Indica si ``password_hash`` es el hash de ``password``."""
        return password_hash == self.hash(password)


class FakeTokenService:
    """Token legible ``"token-<id>"``; ``issued`` registra los ids emitidos en orden."""

    def __init__(self) -> None:
        self.issued: list[int] = []

    def issue(self, user_id: int) -> str:
        """Devuelve ``"token-<user_id>"`` y lo anota en ``issued``."""
        self.issued.append(user_id)
        return f"{_TOKEN_PREFIX}{user_id}"

    def decode(self, token: str) -> int:
        """Devuelve el id de un token emitido con ``issue``; si no, lanza ``TokenError``.

        Acepta solo ``"token-"`` seguido de dígitos ASCII que formen un entero
        positivo.
        """
        if not isinstance(token, str) or not token.startswith(_TOKEN_PREFIX):
            raise TokenError()
        digits = token[len(_TOKEN_PREFIX):]
        if not digits.isascii() or not digits.isdigit():
            raise TokenError()
        user_id = int(digits)
        if user_id < 1:
            raise TokenError()
        return user_id


class FakeUnitOfWork:
    """Unit of Work que solo cuenta llamadas en ``commits`` y ``flushes``."""

    def __init__(self) -> None:
        self.commits = 0
        self.flushes = 0

    def commit(self) -> None:
        """Suma una llamada a ``commits``."""
        self.commits += 1

    def flush(self) -> None:
        """Suma una llamada a ``flushes``."""
        self.flushes += 1
