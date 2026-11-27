"""Catálogo de códigos de error (D7) y error de Configuración."""

from enum import Enum


class ErrorCode(str, Enum):
    """Valores del campo `code` de la Respuesta_de_Error (tabla de D7)."""

    BUSINESS_RULE_VIOLATION = "BUSINESS_RULE_VIOLATION"
    NOT_AUTHENTICATED = "NOT_AUTHENTICATED"
    INVALID_TOKEN = "INVALID_TOKEN"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    INACTIVE_USER = "INACTIVE_USER"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    CONFLICT = "CONFLICT"
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class ConfigurationError(Exception):
    """Configuración inválida; el mensaje nombra la variable y omite su valor."""
