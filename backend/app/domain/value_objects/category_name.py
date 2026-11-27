"""Objeto de valor CategoryName: nombre de Categoría (Req 6.4, 6.5, 7.1, 7.2).

``CategoryName.create`` recorta los espacios iniciales y finales del nombre,
conserva sus mayúsculas visibles y exige de 1 a 50 caracteres (Req 6.4, 6.5);
si no los cumple, lanza ``CategoryNameError``. ``CategoryName.normalize``
calcula el Nombre_Normalizado (sin espacios extremos y en minúsculas) con el
que el Backend detecta Categorías duplicadas. Dos nombres que solo difieren
en mayúsculas y minúsculas o en espacios extremos producen el mismo
Nombre_Normalizado (Req 7.1), y normalizar un Nombre_Normalizado lo deja
idéntico (Req 7.2).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from dataclasses import dataclass
from typing import ClassVar

from app.domain.exceptions.errors import CategoryNameError

_MAX_LENGTH = 50
_NOT_TEXT = "El nombre de la categoría debe ser texto."


@dataclass(frozen=True)
class CategoryName:
    """Nombre de Categoría sin espacios extremos, de 1 a 50 caracteres.

    ``value`` conserva las mayúsculas y minúsculas con que se escribió el
    nombre. Se crea con ``create``. La construcción directa aplica las mismas
    reglas sin recortar, de modo que no existe un ``CategoryName`` inválido.
    """

    value: str
    MAX_LENGTH: ClassVar[int] = _MAX_LENGTH

    def __post_init__(self) -> None:
        if not isinstance(self.value, str):
            raise CategoryNameError(_NOT_TEXT)
        if self.value != self.value.strip():
            raise CategoryNameError(
                "El nombre de la categoría no puede tener espacios iniciales ni finales."
            )
        if not self.value:
            raise CategoryNameError("El nombre de la categoría no puede estar vacío.")
        if len(self.value) > _MAX_LENGTH:
            raise CategoryNameError(
                f"El nombre de la categoría no puede superar {_MAX_LENGTH} caracteres."
            )

    @staticmethod
    def normalize(raw: str) -> str:
        """Devuelve el Nombre_Normalizado de ``raw`` (Req 7.1, 7.2).

        Recorta los espacios extremos y pasa las letras a minúsculas. Es
        idempotente: ``normalize(normalize(x)) == normalize(x)``. No valida la
        longitud. Lanza ``CategoryNameError`` si ``raw`` no es texto.
        """
        if not isinstance(raw, str):
            raise CategoryNameError(_NOT_TEXT)
        return raw.strip().lower()

    @classmethod
    def create(cls, raw: str) -> "CategoryName":
        """Recorta los espacios extremos de ``raw`` y valida el nombre (Req 6.4, 6.5).

        Lanza ``CategoryNameError`` si ``raw`` no es texto o si el nombre
        recortado tiene menos de 1 o más de 50 caracteres.
        """
        if not isinstance(raw, str):
            raise CategoryNameError(_NOT_TEXT)
        return cls(raw.strip())
