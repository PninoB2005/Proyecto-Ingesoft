"""Objeto de valor Email: Correo_Electrónico (Req 2.3 a 2.6).

``Email.normalize`` recorta los espacios iniciales y finales y pasa todas las
letras a minúsculas (Req 2.3). Dos direcciones que solo difieren en
mayúsculas y minúsculas o en espacios extremos producen el mismo valor
(Req 2.5), y normalizar un valor ya normalizado lo deja idéntico (Req 2.6).
``Email.create`` normaliza y valida la forma del correo (Req 2.4); si no la
cumple, lanza ``EmailError``.

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from dataclasses import dataclass
from typing import ClassVar

from app.domain.exceptions.errors import EmailError

_MAX_LENGTH = 254
_NOT_TEXT = "El correo electrónico debe ser texto."
_NOT_NORMALIZED = (
    "El correo electrónico debe estar en minúsculas y sin espacios iniciales "
    "ni finales."
)


def _check_shape(value: str) -> None:
    """Aplica a un correo ya normalizado las reglas de Req 2.4.

    Lanza ``EmailError`` con un mensaje que nombra la primera regla incumplida.
    """
    if not value:
        raise EmailError("El correo electrónico no puede estar vacío.")
    if len(value) > _MAX_LENGTH:
        raise EmailError(
            f"El correo electrónico no puede superar {_MAX_LENGTH} caracteres."
        )
    if any(character.isspace() for character in value):
        raise EmailError("El correo electrónico no puede contener espacios.")
    if value.count("@") != 1:
        raise EmailError(
            "El correo electrónico debe contener exactamente un carácter @."
        )
    local_part, domain_part = value.split("@")
    if not local_part:
        raise EmailError(
            "La parte local del correo electrónico, antes de @, no puede estar vacía."
        )
    if "." not in domain_part:
        raise EmailError(
            "El dominio del correo electrónico, después de @, debe contener un punto."
        )
    if domain_part.startswith(".") or domain_part.endswith("."):
        raise EmailError(
            "El dominio del correo electrónico no puede empezar ni terminar con punto."
        )


@dataclass(frozen=True)
class Email:
    """Correo_Electrónico normalizado que cumple las reglas de Req 2.4.

    ``value`` no tiene espacios y tiene todas las letras en minúsculas. Se
    crea con ``create``. La construcción directa exige un valor ya
    normalizado y aplica las mismas reglas, de modo que no existe un
    ``Email`` inválido.
    """

    value: str
    MAX_LENGTH: ClassVar[int] = _MAX_LENGTH

    def __post_init__(self) -> None:
        if not isinstance(self.value, str):
            raise EmailError(_NOT_TEXT)
        if self.value != self.normalize(self.value):
            raise EmailError(_NOT_NORMALIZED)
        _check_shape(self.value)

    @classmethod
    def normalize(cls, raw: str) -> str:
        """Recorta los espacios extremos y pasa las letras a minúsculas.

        Es idempotente: ``normalize(normalize(x)) == normalize(x)`` (Req 2.6).
        No valida la forma del correo. Lanza ``EmailError`` si ``raw`` no es
        texto.
        """
        if not isinstance(raw, str):
            raise EmailError(_NOT_TEXT)
        return raw.strip().lower()

    @classmethod
    def create(cls, raw: str) -> "Email":
        """Normaliza ``raw`` y valida el resultado (Req 2.3, 2.4).

        Lanza ``EmailError`` si ``raw`` no es texto o si el correo normalizado
        está vacío, supera 254 caracteres, contiene espacios, no contiene
        exactamente un ``@``, tiene la parte local vacía o tiene una parte de
        dominio sin punto o que empieza o termina con punto.
        """
        return cls(cls.normalize(raw))
