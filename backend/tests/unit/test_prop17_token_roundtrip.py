"""Property 17: round trip del Token_de_Acceso (Req 21.4).

Para cualquier Identificador válido, ``decode(issue(user_id)) == user_id``.
``PyJwtTokenService`` firma ``sub`` como texto y ``decode`` lo reconstruye como
entero; la propiedad comprueba que el valor sobrevive al ciclo.

Sin biblioteca de PBT (DT14): pruebas parametrizadas con las fronteras de la
tarea 13.4 (``1``, ``2**31`` y ``2**63 - 1``) más ``GENERATED_CASE_COUNT``
Identificadores válidos generados con ``random.Random(SEED)``.

Se usa ``SystemClock`` (DT4) y no un reloj fijo: PyJWT compara ``exp`` con la
hora real del proceso, así que un reloj en el pasado emitiría tokens ya
expirados. La clave de prueba tiene 32 o más caracteres.
"""

import random

import pytest

from app.core.security import PyJwtTokenService
from app.infrastructure.clock import SystemClock

SEED = 1017
GENERATED_CASE_COUNT = 100
MAX_USER_ID = 2**63 - 1
SECRET_KEY = "clave-de-prueba-con-mas-de-32-caracteres-para-property-17"
ALGORITHM = "HS256"
EXPIRE_MINUTES = 60

TOKEN_SERVICE = PyJwtTokenService(
    secret_key=SECRET_KEY,
    algorithm=ALGORITHM,
    expire_minutes=EXPIRE_MINUTES,
    clock=SystemClock(),
)

# Fronteras de la tarea 13.4.
BOUNDARY_CASES: tuple[int, ...] = (1, 2**31, MAX_USER_ID)


def _generated_cases() -> list[int]:
    """``GENERATED_CASE_COUNT`` Identificadores válidos con semilla fija."""
    rng = random.Random(SEED)
    return [rng.randint(1, MAX_USER_ID) for _ in range(GENERATED_CASE_COUNT)]


ALL_CASES: list[int] = [*BOUNDARY_CASES, *_generated_cases()]


def test_cases_are_valid_identifiers() -> None:
    # Feature: budgetly-backend, Property 17: For any Identificador de Usuario válido, decode(issue(user_id)) SHALL ser igual a user_id.
    # Arrange
    cases = ALL_CASES

    # Act
    invalid = [user_id for user_id in cases if not 1 <= user_id <= MAX_USER_ID]

    # Assert
    assert len(cases) >= len(BOUNDARY_CASES) + GENERATED_CASE_COUNT
    assert invalid == []


@pytest.mark.parametrize("user_id", ALL_CASES)
def test_decode_of_issued_token_recovers_identifier(user_id: int) -> None:
    # Feature: budgetly-backend, Property 17: For any Identificador de Usuario válido, decode(issue(user_id)) SHALL ser igual a user_id.
    # Arrange
    token = TOKEN_SERVICE.issue(user_id)

    # Act
    recovered = TOKEN_SERVICE.decode(token)

    # Assert
    assert recovered == user_id
    assert isinstance(recovered, int)
