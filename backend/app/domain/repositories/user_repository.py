"""Interfaz del Repositorio de Usuarios (Req 40.1).

``UserRepository`` declara solo las operaciones que usan los Casos_de_Uso de
autenticación y administración de Usuarios. La implementación SQLAlchemy vive
en infraestructura (Req 40.2) y las pruebas usan un doble en memoria que
cumple el mismo ``Protocol`` (Req 40.7).

Los métodos de escritura hacen ``flush`` pero no confirman; el Caso_de_Uso
confirma con ``UnitOfWork.commit()`` (DT5). Un Identificador fuera del rango
de ``INTEGER`` de SQLite (1 a 2^63 − 1) se trata como inexistente sin
consultar la Base_de_Datos (DT13).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from typing import Protocol

from app.domain.entities.user import User
from app.domain.value_objects.email import Email


class UserRepository(Protocol):
    """Persistencia de Usuarios."""

    def add(self, user: User) -> User:
        """Persiste un Usuario nuevo y lo devuelve con ``id`` y ``created_at``.

        Hace ``flush`` sin ``commit`` (DT5). ``created_at`` es el instante UTC
        de la persistencia (Req 1.6). Una violación de unicidad del
        Correo_Electrónico se convierte en ``ConflictError`` (Req 3.3).
        """
        ...

    def get_by_id(self, user_id: int) -> User | None:
        """Devuelve el Usuario con ese Identificador o ``None`` si no existe.

        Un Identificador fuera de rango devuelve ``None`` sin consultar (DT13).
        """
        ...

    def get_by_email(self, email: Email) -> User | None:
        """Devuelve el Usuario con ese Correo_Electrónico normalizado o ``None``."""
        ...

    def list_all(self) -> list[User]:
        """Devuelve todos los Usuarios ordenados por ``id`` ascendente (Req 36.2)."""
        ...

    def update(self, user: User) -> User:
        """Persiste los cambios de un Usuario existente y lo devuelve.

        Hace ``flush`` sin ``commit`` (DT5) y conserva ``id`` y ``created_at``
        (Req 1.7).
        """
        ...
