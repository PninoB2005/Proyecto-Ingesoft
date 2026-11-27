"""Entidad Category: Categoría (Req 6, 7, 8).

Una Categoría tiene Identificador, nombre, Tipo_de_Movimiento, descripción y
estado activo (Req 6.1). ``Category.create`` y ``Category.update`` recortan los
espacios extremos del nombre y exigen de 1 a 50 caracteres con
``CategoryName.create`` (Req 6.4, 6.5), rechazan un Tipo_de_Movimiento distinto
de ``INGRESO`` y de ``GASTO`` con ``parse_movement_type`` (Req 6.2) y aceptan
una descripción ``None`` (Categoría sin descripción, Req 6.6) o un texto de 1 a
255 caracteres (Req 6.7). La descripción se guarda tal como se recibe, sin
recortarla: la cadena vacía se rechaza y un texto de 256 o más caracteres
también.

``create`` fija el estado activo en ``True`` (Req 6.3) y deja el Identificador
en ``None`` hasta que el Repositorio persiste la Categoría (Req 6.8).
``update`` valida todos los valores antes de aplicar alguno, de modo que una
modificación rechazada deja la Categoría sin cambios, y conserva el
Identificador (Req 8.3). ``normalized_name`` es el Nombre_Normalizado con el
que el Backend detecta Categorías duplicadas (Req 7.1 a 7.3).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from dataclasses import dataclass
from typing import ClassVar

from app.domain.exceptions.errors import CategoryNameError, DomainError
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.enums import MovementType, parse_movement_type

_DESCRIPTION_MAX_LENGTH = 255


def _check_id(value: object) -> None:
    """Exige ``None`` (Categoría sin persistir) o un entero positivo, no ``bool``."""
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise DomainError(
            "El identificador de la categoría debe ser un número entero positivo."
        )


def _check_description(value: object) -> None:
    """Valida la descripción de una Categoría (Req 6.6, 6.7).

    Acepta ``None`` o un texto de 1 a 255 caracteres. Lanza ``DomainError`` si
    ``value`` no es texto, es la cadena vacía o supera 255 caracteres.
    """
    if value is None:
        return
    if not isinstance(value, str):
        raise DomainError("La descripción de la categoría debe ser texto.")
    if not value:
        raise DomainError("La descripción de la categoría no puede estar vacía.")
    if len(value) > _DESCRIPTION_MAX_LENGTH:
        raise DomainError(
            "La descripción de la categoría no puede superar "
            f"{_DESCRIPTION_MAX_LENGTH} caracteres."
        )


def _check_is_active(value: object) -> None:
    """Exige un estado activo ``bool`` (Req 6.3, 8.5)."""
    if not isinstance(value, bool):
        raise DomainError(
            "El estado activo de la categoría debe ser verdadero o falso."
        )


@dataclass
class Category:
    """Categoría global del catálogo, compartida por todos los Usuarios (D4).

    Se crea con ``create`` y se modifica con ``update``. La construcción
    directa (por ejemplo, al leer de la Base_de_Datos) aplica las mismas
    reglas, de modo que no existe una ``Category`` inválida.
    """

    id: int | None
    name: CategoryName
    type: MovementType
    description: str | None
    is_active: bool
    DESCRIPTION_MAX_LENGTH: ClassVar[int] = _DESCRIPTION_MAX_LENGTH

    def __post_init__(self) -> None:
        _check_id(self.id)
        if not isinstance(self.name, CategoryName):
            raise CategoryNameError(
                "El nombre de la categoría debe ser un CategoryName."
            )
        self.type = parse_movement_type(self.type)
        _check_description(self.description)
        _check_is_active(self.is_active)

    @classmethod
    def create(
        cls,
        *,
        name: str,
        type: MovementType | str,
        description: str | None,
    ) -> "Category":
        """Crea una Categoría nueva, activa y sin persistir (Req 6.2 a 6.7).

        ``name`` se recorta y se valida con ``CategoryName.create``, ``type`` se
        convierte con ``parse_movement_type`` y ``description`` debe ser
        ``None`` o un texto de 1 a 255 caracteres. La Categoría queda con
        ``is_active=True`` e ``id=None``.

        Lanza ``CategoryNameError`` si el nombre es inválido,
        ``MovementTypeError`` si el tipo no es ``INGRESO`` ni ``GASTO`` y
        ``DomainError`` si la descripción es inválida.
        """
        return cls(
            id=None,
            name=CategoryName.create(name),
            type=parse_movement_type(type),
            description=description,
            is_active=True,
        )

    def update(
        self,
        *,
        name: str,
        type: MovementType | str,
        description: str | None,
        is_active: bool,
    ) -> None:
        """Reemplaza nombre, tipo, descripción y estado activo (Req 6.2, 6.4 a 6.7).

        Valida todos los valores con las reglas de ``create`` antes de aplicar
        alguno: si uno es inválido, lanza la misma excepción que ``create`` (o
        ``DomainError`` si ``is_active`` no es un ``bool``) y la Categoría queda
        sin cambios. Conserva el Identificador (Req 8.3).
        """
        new_name = CategoryName.create(name)
        new_type = parse_movement_type(type)
        _check_description(description)
        _check_is_active(is_active)
        self.name = new_name
        self.type = new_type
        self.description = description
        self.is_active = is_active

    @property
    def normalized_name(self) -> str:
        """Nombre_Normalizado de la Categoría (Req 7.1, 7.2).

        Es el nombre sin espacios extremos y en minúsculas, con el que el
        Backend detecta Categorías duplicadas (Req 7.3, 7.4).
        """
        return CategoryName.normalize(self.name.value)
