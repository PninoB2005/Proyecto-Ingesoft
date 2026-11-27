"""Property 16: hash de contraseña con sal aleatoria y verificación (Req 19.3 a 19.5).

``Argon2PasswordHasher`` genera una sal aleatoria en cada llamada a ``hash``,
así que dos hashes de la misma contraseña difieren (Req 19.3). ``verify``
acepta la contraseña original (Req 19.4) y rechaza cualquier otra (Req 19.5).

Sin biblioteca de PBT (DT14): pruebas parametrizadas con las fronteras de la
tarea 13.3 y con ``GENERATED_CASE_COUNT`` contraseñas válidas generadas con
``random.Random(SEED)``. Cada caso trae la contraseña ``p`` y una contraseña
``q`` distinta de ``p`` con un carácter cambiado. El hasher usa Argon2 de bajo
costo para que la prueba sea rápida; la sal sigue siendo aleatoria.
"""

import random
import string

import pytest
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher

from app.core.security import Argon2PasswordHasher
from app.domain.value_objects.password_policy import (
    MAX_PASSWORD_LENGTH,
    MIN_PASSWORD_LENGTH,
)

SEED = 1016
GENERATED_CASE_COUNT = 100
ACCENTED_LETTERS = "áéíóúñÁÉÍÓÚÑ"
ALPHABET = (
    string.ascii_letters + string.digits + string.punctuation + " " + ACCENTED_LETTERS
)

# Un solo hasher de bajo costo compartido por todas las pruebas del módulo.
HASHER = Argon2PasswordHasher(
    PasswordHash((Argon2Hasher(time_cost=1, memory_cost=1024, parallelism=1),))
)

# (contraseña p, contraseña q distinta de p).
Case = tuple[str, str]


def _replace_one_character(rng: random.Random, password: str) -> str:
    """Devuelve ``password`` con un carácter cambiado por otro de ``ALPHABET``.

    La longitud no cambia, así que ``q`` sigue siendo una contraseña válida
    aun cuando ``p`` tiene 128 caracteres.
    """
    position = rng.randrange(len(password))
    replacement = rng.choice(ALPHABET.replace(password[position], ""))
    return password[:position] + replacement + password[position + 1 :]


def _random_password(rng: random.Random) -> str:
    """Contraseña válida de 8 a 128 caracteres de ``ALPHABET``."""
    length = rng.randint(MIN_PASSWORD_LENGTH, MAX_PASSWORD_LENGTH)
    return "".join(rng.choices(ALPHABET, k=length))


# Fronteras de la tarea 13.3: longitudes 8 y 128, tildes y ``ñ``, espacios.
BOUNDARY_CASES: tuple[Case, ...] = (
    ("abcdefgh", "abcdefgi"),
    ("x" * MAX_PASSWORD_LENGTH, "x" * (MAX_PASSWORD_LENGTH - 1) + "y"),
    ("contraseñaÁÉÍÓÚ", "contrasenaÁÉÍÓÚ"),
    ("canción ñandú", "cancion ñandú"),
    ("con espacios en medio", "con espacios en medio "),
    ("        ", "       a"),
)


def _generated_cases() -> list[Case]:
    """``GENERATED_CASE_COUNT`` pares (p, q) generados con semilla fija."""
    rng = random.Random(SEED)
    cases: list[Case] = []
    for _ in range(GENERATED_CASE_COUNT):
        password = _random_password(rng)
        cases.append((password, _replace_one_character(rng, password)))
    return cases


ALL_CASES: list[Case] = [*BOUNDARY_CASES, *_generated_cases()]


def test_cases_are_valid_and_distinct_pairs() -> None:
    # Feature: budgetly-backend, Property 16: For any contraseña válida p, dos invocaciones de hash(p) SHALL producir valores distintos, verify(p, hash(p)) SHALL ser verdadero y, for any contraseña q distinta de p, verify(q, hash(p)) SHALL ser falso.
    # Arrange
    cases = ALL_CASES

    # Act
    invalid = [
        (p, q)
        for p, q in cases
        if p == q
        or not MIN_PASSWORD_LENGTH <= len(p) <= MAX_PASSWORD_LENGTH
        or not MIN_PASSWORD_LENGTH <= len(q) <= MAX_PASSWORD_LENGTH
    ]

    # Assert
    assert len(cases) >= len(BOUNDARY_CASES) + GENERATED_CASE_COUNT
    assert invalid == []


@pytest.mark.parametrize(("password", "other"), ALL_CASES)
def test_hashing_same_password_twice_gives_different_hashes(
    password: str, other: str
) -> None:
    # Feature: budgetly-backend, Property 16: For any contraseña válida p, dos invocaciones de hash(p) SHALL producir valores distintos, verify(p, hash(p)) SHALL ser verdadero y, for any contraseña q distinta de p, verify(q, hash(p)) SHALL ser falso.
    # Arrange
    hasher = HASHER

    # Act
    first_hash = hasher.hash(password)
    second_hash = hasher.hash(password)

    # Assert
    assert first_hash != second_hash
    assert first_hash.startswith("$argon2id$")
    assert password not in first_hash


@pytest.mark.parametrize(("password", "other"), ALL_CASES)
def test_verify_accepts_original_and_rejects_different_password(
    password: str, other: str
) -> None:
    # Feature: budgetly-backend, Property 16: For any contraseña válida p, dos invocaciones de hash(p) SHALL producir valores distintos, verify(p, hash(p)) SHALL ser verdadero y, for any contraseña q distinta de p, verify(q, hash(p)) SHALL ser falso.
    # Arrange
    password_hash = HASHER.hash(password)

    # Act
    accepts_original = HASHER.verify(password, password_hash)
    accepts_other = HASHER.verify(other, password_hash)

    # Assert
    assert accepts_original is True
    assert accepts_other is False
