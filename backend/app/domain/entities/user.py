"""Entidad User: Usuario (Req 1, 2, 4).

Un Usuario tiene Identificador, nombre, Correo_Electrónico, Hash_de_Contraseña,
Rol, Estado_Activo y Fecha_de_Creación (Req 1.1). La contraseña solo se
representa mediante su Hash_de_Contraseña (Req 1.8).

``User.create`` construye un Usuario nuevo: recorta los espacios extremos del
nombre y exige de 1 a 100 caracteres (Req 2.1, 2.2), recibe un ``Email`` ya
normalizado (Req 2.3), asigna el Rol ``USER`` si no se indica otro (Req 1.2),
rechaza un Rol distinto de ``USER`` y de ``ADMIN`` (Req 1.3) y fija el
Estado_Activo en ``True`` (Req 1.4). El Identificador y la Fecha_de_Creación
valen ``None`` hasta que el Repositorio persiste el Usuario (Req 1.5, 1.6).
``set_active`` es el único cambio que admite un Usuario (Req 4.1).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import ClassVar

from app.domain.exceptions.errors import DomainError, EmailError, UserNameError
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import Role, parse_role

_NAME_MAX_LENGTH = 100
_NAME_NOT_TEXT = "El nombre del usuario debe ser texto."


def _check_id(value: object) -> None:
    """Exige ``None`` (Usuario sin persistir) o un entero positivo, no ``bool``."""
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise DomainError(
            "El identificador del usuario debe ser un número entero positivo."
        )


def _check_name(value: object) -> None:
    """Valida un nombre de Usuario ya recortado (Req 2.1, 2.2).

    Lanza ``UserNameError`` si ``value`` no es texto, tiene espacios iniciales
    o finales, está vacío o supera 100 caracteres.
    """
    if not isinstance(value, str):
        raise UserNameError(_NAME_NOT_TEXT)
    if value != value.strip():
        raise UserNameError(
            "El nombre del usuario no puede tener espacios iniciales ni finales."
        )
    if not value:
        raise UserNameError("El nombre del usuario no puede estar vacío.")
    if len(value) > _NAME_MAX_LENGTH:
        raise UserNameError(
            f"El nombre del usuario no puede superar {_NAME_MAX_LENGTH} caracteres."
        )


def _check_password_hash(value: object) -> None:
    """Exige un Hash_de_Contraseña de texto no vacío ni formado solo por espacios.

    El mensaje de error nunca incluye el valor recibido (Req 23.9, 38.7).
    """
    if not isinstance(value, str) or not value.strip():
        raise DomainError("El hash de la contraseña debe ser un texto no vacío.")


def _check_is_active(value: object) -> None:
    """Exige un Estado_Activo ``bool`` (Req 1.4, 4.1)."""
    if not isinstance(value, bool):
        raise DomainError("El estado activo del usuario debe ser verdadero o falso.")


def _check_created_at(value: object) -> None:
    """Exige ``None`` (Usuario sin persistir) o un instante ``datetime`` (Req 1.6)."""
    if value is not None and not isinstance(value, datetime):
        raise DomainError(
            "La fecha de creación del usuario debe ser una fecha con hora."
        )


@dataclass
class User:
    """Usuario de Budgetly con sus Datos_de_Cuenta y su Hash_de_Contraseña.

    Se crea con ``create``. La construcción directa (por ejemplo, al leer de
    la Base_de_Datos) aplica las mismas reglas sin recortar el nombre, de modo
    que no existe un ``User`` inválido. ``password_hash`` se excluye de
    ``repr`` para que no aparezca en mensajes ni en logs (Req 23.9).
    """

    id: int | None
    name: str
    email: Email
    password_hash: str = field(repr=False)
    role: Role
    is_active: bool
    created_at: datetime | None
    NAME_MAX_LENGTH: ClassVar[int] = _NAME_MAX_LENGTH

    def __post_init__(self) -> None:
        _check_id(self.id)
        _check_name(self.name)
        if not isinstance(self.email, Email):
            raise EmailError("El correo electrónico del usuario debe ser un Email.")
        _check_password_hash(self.password_hash)
        self.role = parse_role(self.role)
        _check_is_active(self.is_active)
        _check_created_at(self.created_at)

    @staticmethod
    def normalize_name(raw: str) -> str:
        """Recorta los espacios extremos de ``raw`` y valida el nombre (Req 2.1, 2.2).

        Devuelve el nombre recortado. Lanza ``UserNameError`` si ``raw`` no es
        texto o si el nombre recortado tiene menos de 1 o más de 100
        caracteres.
        """
        if not isinstance(raw, str):
            raise UserNameError(_NAME_NOT_TEXT)
        name = raw.strip()
        _check_name(name)
        return name

    @classmethod
    def create(
        cls,
        *,
        name: str,
        email: Email,
        password_hash: str,
        role: Role | str = Role.USER,
    ) -> "User":
        """Crea un Usuario nuevo, activo y sin persistir (Req 1.2 a 1.4, 2.1 a 2.3).

        ``name`` se recorta con ``normalize_name``. ``email`` debe ser un
        ``Email``, que ya está normalizado. ``role`` vale ``Role.USER`` si se
        omite y se convierte con ``parse_role``. El Usuario queda con
        ``is_active=True``, ``id=None`` y ``created_at=None``.

        Lanza ``UserNameError`` si el nombre es inválido, ``DomainError`` si el
        Rol no es ``USER`` ni ``ADMIN`` o si ``password_hash`` no es un texto
        no vacío, y ``EmailError`` si ``email`` no es un ``Email``.
        """
        return cls(
            id=None,
            name=cls.normalize_name(name),
            email=email,
            password_hash=password_hash,
            role=parse_role(role),
            is_active=True,
            created_at=None,
        )

    def set_active(self, is_active: bool) -> None:
        """Cambia el Estado_Activo (Req 4.1).

        Pedir el Estado_Activo que el Usuario ya tiene lo deja idéntico
        (Req 4.2). Lanza ``DomainError`` sin cambiar el Usuario si
        ``is_active`` no es un ``bool``.
        """
        _check_is_active(is_active)
        self.is_active = is_active

    def rename(self, name: str) -> None:
        """Cambia el nombre del Usuario recortándolo y validándolo (Req 2.1, 2.2).

        Lanza ``UserNameError`` sin cambiar el Usuario si ``name`` no es texto
        o si el nombre recortado queda fuera de 1 a 100 caracteres.
        """
        self.name = User.normalize_name(name)

    def change_email(self, email: Email) -> None:
        """Cambia el Correo_Electrónico del Usuario (Req 2.3).

        ``email`` debe ser un ``Email`` ya normalizado. Lanza ``EmailError``
        sin cambiar el Usuario si no lo es.
        """
        if not isinstance(email, Email):
            raise EmailError("El correo electrónico del usuario debe ser un Email.")
        self.email = email

    def set_password_hash(self, password_hash: str) -> None:
        """Reemplaza el Hash_de_Contraseña del Usuario (Req 1.8).

        El mensaje de error nunca incluye el valor recibido (Req 23.9, 38.7).
        Lanza ``DomainError`` sin cambiar el Usuario si el hash no es un texto
        no vacío.
        """
        _check_password_hash(password_hash)
        self.password_hash = password_hash
