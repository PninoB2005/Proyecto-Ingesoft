"""Caso_de_Uso ListUsers: lista de Usuarios para un ADMIN (Req 36.2, 5.2).

El Repositorio devuelve los Usuarios ordenados por Identificador ascendente.
La restricción al Rol ``ADMIN`` (Req 5.1, 36.1) y la entrega de solo los
Datos_de_Cuenta (Req 5.2) corresponden a la API y a su esquema de salida.

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.3).
"""

from app.domain.entities.user import User
from app.domain.repositories.user_repository import UserRepository


class ListUsers:
    """Devuelve todos los Usuarios ordenados por ``id`` ascendente (Req 36.2)."""

    def __init__(self, users: UserRepository) -> None:
        self._users = users

    def execute(self) -> list[User]:
        """Devuelve la lista de ``list_all`` en el orden del Repositorio."""
        return self._users.list_all()
