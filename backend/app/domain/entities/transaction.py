"""Entidad Transaction: Transacción (Req 10, 11, 12, 13).

Una Transacción tiene Identificador, Identificador del Propietario,
Identificador de la Categoría, Tipo_de_Movimiento, Monto,
Fecha_de_Transacción, descripción y Fecha_de_Creación (Req 10.1).

``Transaction.create`` valida, en este orden, el Identificador del
Propietario (entero positivo, Req 13.1), el Tipo_de_Movimiento (``INGRESO`` o
``GASTO``, Req 10.2), el Monto (un ``Money`` mayor que cero, Req 10.4), la
Categoría (una ``Category`` con Identificador y del mismo Tipo_de_Movimiento,
Req 11.2), la Fecha_de_Transacción (dentro del Rango_de_Fechas_Soportado,
Req 12.1) y la descripción (``None`` o de 1 a 255 caracteres, Req 10.8,
10.9). El Identificador de la Categoría se toma de ``category.id``.

``update`` valida los valores nuevos con las mismas reglas antes de aplicar
alguno, de modo que una modificación rechazada deja la Transacción sin
cambios, y conserva Identificador, Propietario y Fecha_de_Creación
(Req 13.5). ``period`` es el Período de la Fecha_de_Transacción (Req 12.3) e
``is_owned_by`` decide si un Usuario es el Propietario (Req 13.2).

El estado activo de la Categoría no se comprueba aquí: el Caso_de_Uso lo
exige con ``ensure_assignable_category`` solo cuando asigna una Categoría
nueva (Req 11.3 a 11.5).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import ClassVar

from app.domain.entities.category import Category
from app.domain.exceptions.errors import (
    CategoryTypeMismatchError,
    DomainError,
    MoneyError,
    OwnershipError,
)
from app.domain.value_objects.enums import MovementType, parse_movement_type
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period
from app.domain.value_objects.transaction_date import ensure_supported_date

_DESCRIPTION_MAX_LENGTH = 255
_ZERO = Decimal("0")


def _is_positive_int(value: object) -> bool:
    """Indica si ``value`` es un ``int`` mayor que cero y no un ``bool``."""
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _check_id(value: object) -> None:
    """Exige ``None`` (Transacción sin persistir) o un entero positivo, no ``bool``."""
    if value is not None and not _is_positive_int(value):
        raise DomainError(
            "El identificador de la transacción debe ser un número entero positivo."
        )


def _check_owner_id(value: object) -> None:
    """Exige un Identificador del Propietario entero positivo, no ``bool`` (Req 13.1).

    ``None`` (Propietario ausente) también se rechaza con ``OwnershipError``.
    """
    if not _is_positive_int(value):
        raise OwnershipError(
            "El identificador del propietario de la transacción debe ser un "
            "número entero positivo."
        )


def _check_category_id(value: object) -> None:
    """Exige un Identificador de Categoría entero positivo, no ``bool``."""
    if not _is_positive_int(value):
        raise DomainError(
            "El identificador de la categoría de la transacción debe ser un "
            "número entero positivo."
        )


def _check_amount(value: object) -> None:
    """Exige un Monto ``Money`` mayor que cero (Req 10.4).

    ``Money`` ya garantiza 2 cifras decimales y la cota (Req 10.5, 10.6). El
    cero negativo (``-0.00``) no es mayor que cero y también se rechaza.
    """
    if not isinstance(value, Money):
        raise MoneyError("El monto de la transacción debe ser un Money.")
    if value.amount <= _ZERO:
        raise MoneyError("El monto de la transacción debe ser mayor que cero.")


def _check_category(category: object, movement_type: MovementType) -> int:
    """Valida la Categoría indicada y devuelve su Identificador (Req 11.2).

    Lanza ``DomainError`` si ``category`` no es una ``Category`` o no tiene
    Identificador (no está persistida) y ``CategoryTypeMismatchError`` si su
    Tipo_de_Movimiento difiere de ``movement_type``.
    """
    if not isinstance(category, Category):
        raise DomainError("La categoría de la transacción debe ser una Categoría.")
    if not _is_positive_int(category.id):
        raise DomainError(
            "La categoría de la transacción debe tener un identificador asignado."
        )
    if category.type != movement_type:
        raise CategoryTypeMismatchError(
            "El tipo de movimiento de la transacción debe coincidir con el de "
            "su categoría."
        )
    return category.id


def _check_description(value: object) -> None:
    """Valida la descripción de una Transacción (Req 10.8, 10.9).

    Acepta ``None`` (Transacción sin descripción) o un texto de 1 a 255
    caracteres, que se guarda sin recortar. Lanza ``DomainError`` si
    ``value`` no es texto, es la cadena vacía o supera 255 caracteres.
    """
    if value is None:
        return
    if not isinstance(value, str):
        raise DomainError("La descripción de la transacción debe ser texto.")
    if not value:
        raise DomainError("La descripción de la transacción no puede estar vacía.")
    if len(value) > _DESCRIPTION_MAX_LENGTH:
        raise DomainError(
            "La descripción de la transacción no puede superar "
            f"{_DESCRIPTION_MAX_LENGTH} caracteres."
        )


def _check_created_at(value: object) -> None:
    """Exige ``None`` (Transacción sin persistir) o un instante ``datetime`` (Req 10.10)."""
    if value is not None and not isinstance(value, datetime):
        raise DomainError(
            "La fecha de creación de la transacción debe ser una fecha con hora."
        )


@dataclass
class Transaction:
    """Ingreso o gasto de un Usuario, asociado a una Categoría (Req 10.1).

    Se crea con ``create`` y se modifica con ``update``. La construcción
    directa (por ejemplo, al leer de la Base_de_Datos) aplica las mismas
    reglas a cada atributo, de modo que no existe una ``Transaction``
    inválida. La coincidencia con el Tipo_de_Movimiento de la Categoría se
    comprueba en ``create`` y ``update``, que reciben la ``Category``
    completa y no solo su Identificador.
    """

    id: int | None
    owner_id: int
    category_id: int
    type: MovementType
    amount: Money
    transaction_date: date
    description: str | None
    created_at: datetime | None
    DESCRIPTION_MAX_LENGTH: ClassVar[int] = _DESCRIPTION_MAX_LENGTH

    def __post_init__(self) -> None:
        _check_id(self.id)
        _check_owner_id(self.owner_id)
        _check_category_id(self.category_id)
        self.type = parse_movement_type(self.type)
        _check_amount(self.amount)
        ensure_supported_date(self.transaction_date)
        _check_description(self.description)
        _check_created_at(self.created_at)

    @classmethod
    def create(
        cls,
        *,
        owner_id: int,
        category: Category,
        type: MovementType | str,
        amount: Money,
        transaction_date: date,
        description: str | None,
    ) -> "Transaction":
        """Crea una Transacción nueva y sin persistir (Req 10, 11.2, 12.1, 13.1).

        Valida en este orden y lanza la excepción indicada:

        1. ``owner_id`` entero positivo, no ``bool`` (``OwnershipError``, Req 13.1).
        2. ``type`` ``INGRESO`` o ``GASTO`` (``MovementTypeError``, Req 10.2).
        3. ``amount`` ``Money`` mayor que cero (``MoneyError``, Req 10.4).
        4. ``category`` ``Category`` con Identificador (``DomainError``) y del
           mismo Tipo_de_Movimiento (``CategoryTypeMismatchError``, Req 11.2).
        5. ``transaction_date`` dentro del Rango_de_Fechas_Soportado
           (``TransactionDateError``, Req 12.1).
        6. ``description`` ``None`` o de 1 a 255 caracteres (``DomainError``,
           Req 10.8, 10.9).

        ``category_id`` se toma de ``category.id``. La Transacción queda con
        ``id=None`` y ``created_at=None`` hasta que el Repositorio la persiste
        (Req 10.10).
        """
        _check_owner_id(owner_id)
        movement_type = parse_movement_type(type)
        _check_amount(amount)
        category_id = _check_category(category, movement_type)
        ensure_supported_date(transaction_date)
        _check_description(description)
        return cls(
            id=None,
            owner_id=owner_id,
            category_id=category_id,
            type=movement_type,
            amount=amount,
            transaction_date=transaction_date,
            description=description,
            created_at=None,
        )

    def update(
        self,
        *,
        category: Category,
        type: MovementType | str,
        amount: Money,
        transaction_date: date,
        description: str | None,
    ) -> None:
        """Reemplaza Categoría, tipo, Monto, fecha y descripción (Req 10, 11.2, 12.1).

        Valida los valores nuevos con las reglas y el orden de los pasos 2 a 6
        de ``create`` antes de aplicar alguno: si uno es inválido, lanza la
        misma excepción que ``create`` y la Transacción queda sin cambios.
        Conserva ``id``, ``owner_id`` y ``created_at`` (Req 13.5).
        """
        movement_type = parse_movement_type(type)
        _check_amount(amount)
        category_id = _check_category(category, movement_type)
        ensure_supported_date(transaction_date)
        _check_description(description)
        self.category_id = category_id
        self.type = movement_type
        self.amount = amount
        self.transaction_date = transaction_date
        self.description = description

    @property
    def period(self) -> Period:
        """Período de la Transacción: mes y año de su Fecha_de_Transacción (Req 12.3).

        No depende del día ni de la Fecha_Actual, así que una
        Transacción_Futura pertenece al Período de su propia fecha (Req 12.2).
        """
        return Period.from_date(self.transaction_date)

    def is_owned_by(self, user_id: int) -> bool:
        """Indica si el Usuario con Identificador ``user_id`` es el Propietario (Req 13.2).

        Es verdadero solo si ``user_id`` es un entero positivo, no ``bool``,
        igual a ``owner_id``. ``None`` (Usuario sin persistir) da falso.
        """
        return _is_positive_int(user_id) and user_id == self.owner_id
