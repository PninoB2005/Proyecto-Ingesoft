"""Excepciones de la capa de aplicación.

Los Casos_de_Uso y las dependencias de autenticación lanzan estas
excepciones; los manejadores de ``app.core.error_handlers`` las traducen al
código HTTP y al ``code`` de la tabla de D7 (Req 37.10). ``AuthFailure``
sustituye a ``ErrorCode`` porque la aplicación no puede importar ``app.core``
(Req 39.3): el manejador traduce cada valor al ``ErrorCode`` del mismo nombre.

Este módulo solo usa la biblioteca estándar.
"""

from enum import Enum


class ApplicationError(Exception):
    """Error de un Caso_de_Uso que no es una regla del Dominio.

    ``message`` se escribe en español (Req 38.5). Si se omite, se usa el
    ``default_message`` de la clase.
    """

    default_message = "No se pudo completar la operación."

    def __init__(self, message: str | None = None) -> None:
        self.message = self.default_message if message is None else message
        super().__init__(self.message)


class ConflictError(ApplicationError):
    """El recurso entra en conflicto con otro existente: 409 ``CONFLICT``."""

    default_message = "El recurso entra en conflicto con otro existente."


class NotFoundError(ApplicationError):
    """Recurso inexistente o ajeno (D9): 404 ``NOT_FOUND``."""

    default_message = "El recurso solicitado no existe."


class AuthorizationError(ApplicationError):
    """El Usuario_Autenticado no tiene el Rol requerido: 403 ``FORBIDDEN`` (Req 22.4)."""

    default_message = "No tiene permisos para realizar esta operación."


class AuthFailure(str, Enum):
    """Causa concreta de un error de autenticación (D6, D7)."""

    NOT_AUTHENTICATED = "NOT_AUTHENTICATED"
    INVALID_TOKEN = "INVALID_TOKEN"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    INACTIVE_USER = "INACTIVE_USER"


_AUTH_MESSAGES: dict[AuthFailure, str] = {
    AuthFailure.NOT_AUTHENTICATED: "Se requiere autenticación.",
    AuthFailure.INVALID_TOKEN: "El token de acceso no es válido o ha expirado.",
    AuthFailure.INVALID_CREDENTIALS: "Correo electrónico o contraseña incorrectos.",
    AuthFailure.INACTIVE_USER: "La cuenta del usuario está desactivada.",
}


class AuthenticationError(ApplicationError):
    """Fallo de autenticación: 401 con el ``code`` de ``failure`` (D6, D7).

    Si se omite ``message``, se usa el mensaje en español de ``failure``.
    """

    default_message = "No se pudo autenticar al usuario."

    def __init__(self, failure: AuthFailure, message: str | None = None) -> None:
        self.failure = AuthFailure(failure)
        super().__init__(_AUTH_MESSAGES[self.failure] if message is None else message)


class TokenError(AuthenticationError):
    """Token_de_Acceso inválido, expirado o de un Usuario inexistente (Req 21.5, 21.6)."""

    def __init__(self, message: str | None = None) -> None:
        super().__init__(AuthFailure.INVALID_TOKEN, message)
