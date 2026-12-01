"""Metadatos de OpenAPI y respuestas de error documentadas (Req 49)."""

from app.core.exceptions import ErrorCode
from app.presentation.schemas.errors import ErrorResponse

API_TITLE = "Budgetly API"
API_VERSION = "1.0.0"
API_DESCRIPTION = (
    "API del backend de Budgetly: autenticación, transacciones, presupuestos, "
    "categorías, dashboard y administración de usuarios."
)

OPENAPI_TAGS = [
    {"name": "auth", "description": "Registro, inicio de sesión y usuario actual."},
    {"name": "transactions", "description": "Ingresos y gastos del usuario."},
    {"name": "budgets", "description": "Presupuestos mensuales por categoría."},
    {"name": "categories", "description": "Catálogo global de categorías."},
    {"name": "dashboard", "description": "Resúmenes y estado financiero."},
    {"name": "admin", "description": "Administración de usuarios (solo ADMIN)."},
]

_MESSAGES = {
    400: "Error de regla de negocio.",
    401: "No autenticado o token inválido.",
    403: "Sin permisos.",
    404: "Recurso no encontrado.",
    405: "Método no permitido.",
    409: "Conflicto con un recurso existente.",
    422: "Error de validación.",
    500: "Error interno.",
}


def error_responses(*status_codes: int) -> dict:
    return {
        code: {
            "model": ErrorResponse,
            "description": _MESSAGES.get(code, "Error."),
        }
        for code in status_codes
    }
