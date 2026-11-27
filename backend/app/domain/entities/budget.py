"""Entidad Budget: Presupuesto (Req 13, 14, 15).

Un Presupuesto tiene Identificador, Identificador del Propietario,
Identificador de la Categoría, Límite, Período (mes y año) y
Fecha_de_Creación (Req 14.1).

``Budget.create`` valida, en este orden, el Identificador del Propietario
(entero positivo, Req 13.1), el Límite (un ``Money`` mayor que cero, Req 14.2,
14.3), la Categoría (una ``Category`` con Identificador y de tipo ``GASTO``,
Req 14.6) y el Período (un ``Period``, que ya garantiza mes y año en rango,
Req 14.4). El Identificador de la Categoría se toma de ``category.id``.

``update`` valida los valores nuevos con las mismas reglas antes de aplicar
alguno, de modo que una modificación rechazada deja el Presupuesto sin
cambios, y conserva Identificador, Propietario y Fecha_de_Creación
(Req 13.5). ``same_slot_as`` indica si dos Presupuestos ocupan el mismo
espacio de Propietario, Categoría, mes y año (Req 15.1) e ``is_owned_by``
decide si un Usuario es el Propietario (Req 13.2).

El estado activo de la Categoría no se comprueba aquí: el Caso_de_Uso lo
exige con ``ensure_assignable_category`` solo cuando asigna una Categoría
nueva (Req 14.7).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from app.domain.entities.category import Category
from app.domain.exceptions.errors import (
    CategoryTypeMismatchError,
    DomainError,
    MoneyError,
    OwnershipError,
    PeriodError,
)
from app.domain.value_objects.enums import MovementType
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period

_ZERO = Decimal("0")


def _is_positive_int(value: object) -> bool:
    """Indica si ``value`` es un ``int`` mayor que cero y no un ``bool``."""
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _check_id(value: object) -> None:
    """Exige ``None`` (Presupuesto sin persistir) o un entero positivo, no ``bool``."""
    if value is not None and not _is_positive_int(value):
        raise DomainError(
            "El identificador del presupuesto debe ser un número entero positivo."
        )


def _check_owner_id(value: object) -> None:
    """Exige un Identificador del Propietario entero positivo, no ``bool`` (Req 13.1).

    ``None`` (Propietario ausente) también se rechaza con ``OwnershipError``.
    """
    if not _is_positive_int(value):
        raise OwnershipError(
            "El identificador del propietario del presupuesto debe ser un "
            "número entero positivo."
        )


def _check_category_id(value: object) -> None:
    """Exige un Identificador de Categoría entero positivo, no ``bool``."""
    if not _is_positive_int(value):
        raise DomainError(
            "El identificador de la categoría del presupuesto debe ser un "
            "número entero positivo."
        )


def _check_limit(value: object) -> None:
    """Exige un Límite ``Money`` mayor que cero (Req 14.2, 14.3).

    ``Money`` ya garantiza 2 cifras decimales y la cota (Req 14.3). El cero
    negativo (``-0.00``) no es mayor que cero y también se rechaza.
    """
    if not isinstance(value, Money):
        raise MoneyError("El límite del presupuesto debe ser un Money.")
    if value.amount <= _ZERO:
        raise MoneyError("El límite del presupuesto debe ser mayor que cero.")


def _check_category(category: object) -> int:
    """Valida la Categoría indicada y devuelve su Identificador (Req 14.6).

    Lanza ``DomainError`` si ``category`` no es una ``Category`` o no tiene
    Identificador (no está persistida) y ``CategoryTypeMismatchError`` si su
    Tipo_de_Movimiento no es ``GASTO``.
    """
    if not isinstance(category, Category):
        raise DomainError("La categoría del presupuesto debe ser una Categoría.")
    if not _is_positive_int(category.id):
        raise DomainError(
            "La categoría del presupuesto debe tener un identificador asignado."
        )
    if category.type != MovementType.GASTO:
        raise CategoryTypeMismatchError(
            "La categoría del presupuesto debe ser de tipo GASTO."
        )
    return category.id


def _check_period(value: object) -> None:
    """Exige un ``Period`` (Req 14.4).

    ``Period`` ya garantiza un mes de 1 a 12 y un año de 2000 a 2100.
    """
    if not isinstance(value, Period):
        raise PeriodError("El período del presupuesto debe ser un Period.")


def _check_created_at(value: object) -> None:
    """Exige ``None`` (Presupuesto sin persistir) o un instante ``datetime`` (Req 14.8)."""
    if value is not None and not isinstance(value, datetime):
        raise DomainError(
            "La fecha de creación del presupuesto debe ser una fecha con hora."
        )


@dataclass
class Budget:
    """Límite mensual de gasto de un Usuario para una Categoría (Req 14.1).

    Se crea con ``create`` y se modifica con ``update``. La construcción
    directa (por ejemplo, al leer de la Base_de_Datos) aplica las mismas
    reglas a cada atributo, de modo que no existe un ``Budget`` inválido. El
    tipo ``GASTO`` de la Categoría se comprueba en ``create`` y ``update``,
    que reciben la ``Category`` completa y no solo su Identificador.
    """

    id: int | None
    owner_id: int
    category_id: int
    limit: Money
    period: Period
    created_at: datetime | None

    def __post_init__(self) -> None:
        _check_id(self.id)
        _check_owner_id(self.owner_id)
        _check_category_id(self.category_id)
        _check_limit(self.limit)
        _check_period(self.period)
        _check_created_at(self.created_at)

    @classmethod
    def create(
        cls,
        *,
        owner_id: int,
        category: Category,
        limit: Money,
        period: Period,
    ) -> "Budget":
        """Crea un Presupuesto nuevo y sin persistir (Req 13.1, 14.1 a 14.4, 14.6).

        Valida en este orden y lanza la excepción indicada:

        1. ``owner_id`` entero positivo, no ``bool`` (``OwnershipError``, Req 13.1).
        2. ``limit`` ``Money`` mayor que cero (``MoneyError``, Req 14.2).
        3. ``category`` ``Category`` con Identificador (``DomainError``) y de
           tipo ``GASTO`` (``CategoryTypeMismatchError``, Req 14.6).
        4. ``period`` ``Period`` (``PeriodError``, Req 14.4).

        ``category_id`` se toma de ``category.id``. El Presupuesto queda con
        ``id=None`` y ``created_at=None`` hasta que el Repositorio lo persiste
        (Req 14.8).
        """
        _check_owner_id(owner_id)
        _check_limit(limit)
        category_id = _check_category(category)
        _check_period(period)
        return cls(
            id=None,
            owner_id=owner_id,
            category_id=category_id,
            limit=limit,
            period=period,
            created_at=None,
        )

    def update(self, *, category: Category, limit: Money, period: Period) -> None:
        """Reemplaza Categoría, Límite y Período (Req 14.2, 14.4, 14.6).

        Valida los valores nuevos con las reglas y el orden de los pasos 2 a 4
        de ``create`` antes de aplicar alguno: si uno es inválido, lanza la
        misma excepción que ``create`` y el Presupuesto queda sin cambios.
        Conserva ``id``, ``owner_id`` y ``created_at`` (Req 13.5).
        """
        _check_limit(limit)
        category_id = _check_category(category)
        _check_period(period)
        self.category_id = category_id
        self.limit = limit
        self.period = period

    def same_slot_as(self, other: "Budget") -> bool:
        """Indica si ``other`` ocupa el mismo espacio que este Presupuesto (Req 15.1).

        Es verdadero si y solo si coinciden Propietario, Categoría, mes y año.
        El Límite y el Identificador no influyen. Lanza ``TypeError`` si
        ``other`` no es un ``Budget``.
        """
        if not isinstance(other, Budget):
            raise TypeError(
                "Solo se puede comparar el espacio de un presupuesto con otro "
                "presupuesto."
            )
        return (
            self.owner_id == other.owner_id
            and self.category_id == other.category_id
            and self.period.month == other.period.month
            and self.period.year == other.period.year
        )

    def is_owned_by(self, user_id: int) -> bool:
        """Indica si el Usuario con Identificador ``user_id`` es el Propietario (Req 13.2).

        Es verdadero solo si ``user_id`` es un entero positivo, no ``bool``,
        igual a ``owner_id``. ``None`` (Usuario sin persistir) da falso.
        """
        return _is_positive_int(user_id) and user_id == self.owner_id
