"""Enumeraciones del Dominio y su conversión desde texto.

``MovementType`` es el Tipo_de_Movimiento (Req 6.2, 10.2), ``Role`` es el Rol
de un Usuario (Req 1.2, 1.3) y ``BudgetStatus`` es el estado de un Presupuesto
(Req 16.5 a 16.9). Las funciones ``parse_*`` aceptan un miembro del enum o su
texto exacto, sin recortar espacios ni cambiar mayúsculas, y rechazan
cualquier otro valor con un Error_de_Regla_de_Negocio.

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from enum import Enum

from app.domain.exceptions.errors import DomainError, MovementTypeError


class MovementType(str, Enum):
    """Tipo_de_Movimiento de Transacciones y Categorías."""

    INGRESO = "INGRESO"
    GASTO = "GASTO"


class Role(str, Enum):
    """Rol de un Usuario."""

    USER = "USER"
    ADMIN = "ADMIN"


class BudgetStatus(str, Enum):
    """Estado de un Presupuesto según su Gasto_Acumulado."""

    OK = "OK"
    WARNING = "WARNING"
    EXCEEDED = "EXCEEDED"


def parse_movement_type(value: MovementType | str) -> MovementType:
    """Convierte ``value`` en ``MovementType`` (Req 6.2, 10.2).

    Acepta ``MovementType.INGRESO``, ``MovementType.GASTO`` o los textos
    ``"INGRESO"`` y ``"GASTO"``. Cualquier otro valor lanza
    ``MovementTypeError``.
    """
    try:
        return MovementType(value)
    except ValueError:
        raise MovementTypeError(
            "El tipo de movimiento debe ser INGRESO o GASTO."
        ) from None


def parse_role(value: Role | str) -> Role:
    """Convierte ``value`` en ``Role`` (Req 1.3).

    Acepta ``Role.USER``, ``Role.ADMIN`` o los textos ``"USER"`` y
    ``"ADMIN"``. Cualquier otro valor lanza ``DomainError``.
    """
    try:
        return Role(value)
    except ValueError:
        raise DomainError("El rol debe ser USER o ADMIN.") from None
