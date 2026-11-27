"""Adaptadores de seguridad: hash de contraseñas y Token_de_Acceso.

``Argon2PasswordHasher`` implementa el puerto ``PasswordHasher`` con pwdlib
(Req 19) y ``PyJwtTokenService`` implementa el puerto ``TokenService`` con
PyJWT (Req 21). La capa de aplicación depende solo de los puertos (Req 40.5).

Ningún mensaje de error ni registro incluye contraseñas, hashes ni tokens
(Req 23.9). Este módulo no registra nada.
"""

from datetime import timedelta

import jwt
from pwdlib import PasswordHash
from pwdlib.exceptions import HashVerificationError, UnknownHashError

from app.application.exceptions import TokenError
from app.application.ports import Clock

_MAX_USER_ID = 2**63 - 1
"""Mayor Identificador representable en una columna ``INTEGER`` de SQLite."""


class Argon2PasswordHasher:
    """Hash Argon2id con sal aleatoria por llamada (Req 19.1 a 19.5)."""

    def __init__(self, password_hash: PasswordHash | None = None) -> None:
        self._password_hash = (
            PasswordHash.recommended() if password_hash is None else password_hash
        )

    def hash(self, password: str) -> str:
        """Devuelve el hash codificado ``$argon2id$...`` (Req 19.1, 19.2)."""
        return self._password_hash.hash(password)

    def verify(self, password: str, password_hash: str) -> bool:
        """Indica si la contraseña corresponde al hash (Req 19.4, 19.5).

        Un hash que pwdlib no reconoce o que está mal formado se trata como
        una contraseña rechazada y devuelve ``False``.
        """
        try:
            return self._password_hash.verify(password, password_hash)
        except (UnknownHashError, HashVerificationError):
            return False


class PyJwtTokenService:
    """Emite y valida el Token_de_Acceso firmado con PyJWT (Req 21).

    ``iat`` y ``exp`` se fijan con el ``Clock`` recibido. PyJWT valida ``exp``
    (e ``iat``) contra la hora real del proceso, por eso la composición usa
    ``SystemClock`` para este servicio (DT4).
    """

    def __init__(
        self,
        secret_key: str,
        algorithm: str,
        expire_minutes: int,
        clock: Clock,
    ) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._expire_minutes = expire_minutes
        self._clock = clock

    def issue(self, user_id: int) -> str:
        """Firma un token con solo ``sub``, ``iat`` y ``exp`` (Req 21.1 a 21.3)."""
        issued_at = int(self._clock.now().timestamp())
        expires_at = issued_at + int(
            timedelta(minutes=self._expire_minutes).total_seconds()
        )
        payload = {"sub": str(user_id), "iat": issued_at, "exp": expires_at}
        return jwt.encode(payload, self._secret_key, algorithm=self._algorithm)

    def decode(self, token: str) -> int:
        """Devuelve el Identificador del ``sub`` o lanza ``TokenError`` (Req 21.4, 21.5)."""
        try:
            claims = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._algorithm],
                options={"require": ["sub", "exp"]},
            )
        except jwt.PyJWTError:
            raise TokenError() from None
        return _parse_subject(claims.get("sub"))


def _parse_subject(subject: object) -> int:
    """Convierte ``sub`` en un Identificador entero de 1 a 2**63 - 1."""
    if not isinstance(subject, str) or not subject.isascii() or not subject.isdigit():
        raise TokenError()
    user_id = int(subject)
    if user_id < 1 or user_id > _MAX_USER_ID:
        raise TokenError()
    return user_id
