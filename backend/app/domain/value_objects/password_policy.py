"""Política de longitud de contraseña (Req 18.5, 25.3).

Una contraseña válida tiene de ``MIN_PASSWORD_LENGTH`` (8) a
``MAX_PASSWORD_LENGTH`` (128) caracteres, ambos inclusive. El esquema de
entrada del registro aplica el mismo límite con un Error_de_Validación
(Req 18.5); el Dominio lo repite como defensa en profundidad y para la
Utilidad_de_Inicialización (Req 25.3). Los mensajes de error nunca incluyen
la contraseña (Req 25.8, 38.7).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from typing import Final

from app.domain.exceptions.errors import PasswordPolicyError

MIN_PASSWORD_LENGTH: Final = 8
MAX_PASSWORD_LENGTH: Final = 128


def validate_password_length(password: str) -> None:
    """Comprueba que ``password`` tenga de 8 a 128 caracteres.

    Lanza ``PasswordPolicyError`` si ``password`` no es texto o si su
    longitud queda fuera de ese intervalo. No devuelve nada si la cumple.
    """
    if not isinstance(password, str):
        raise PasswordPolicyError("La contraseña debe ser texto.")
    if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
        raise PasswordPolicyError(
            "La contraseña debe tener entre "
            f"{MIN_PASSWORD_LENGTH} y {MAX_PASSWORD_LENGTH} caracteres."
        )
