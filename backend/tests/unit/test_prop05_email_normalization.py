"""Property 5: normalización del Correo_Electrónico (Req 2.5, 2.6).

``Email.normalize`` recorta los espacios en blanco iniciales y finales y pasa
las letras a minúsculas. La prueba comprueba que las variaciones de un correo
que difieren solo en mayúsculas o en espacios en blanco iniciales y finales
dan el mismo valor con ``Email.normalize`` y con ``Email.create``, y que
normalizar otra vez ese valor no lo cambia.

Sin biblioteca de PBT (DT14): una sola prueba parametrizada con las fronteras
de la tarea 2.6 y con ``GENERATED_CASE_COUNT`` correos distintos generados con
``random.Random(SEED)``. Cada caso trae el correo normalizado esperado y sus
variaciones. El valor esperado es el correo generado, que ya está en
minúsculas y sin espacios, así que no se calcula con ``Email``.
"""

import random
import string

import pytest

from app.domain.value_objects.email import Email

SEED = 1007
GENERATED_CASE_COUNT = 100
# Variaciones con mayúsculas al azar y espacios extremos por correo generado.
MIXED_CASE_VARIATIONS = 3
# Máximo de caracteres de espacio en blanco que se agregan a cada lado.
MAX_PADDING = 3
LETTERS_AND_DIGITS = string.ascii_lowercase + string.digits

# (correo normalizado esperado, variaciones que deben normalizar a ese correo).
Case = tuple[str, tuple[str, ...]]

# Fronteras de la tarea 2.6 agrupadas por el correo normalizado esperado. La
# primera variación de cada grupo es ese mismo correo, ya normalizado.
BOUNDARY_CASES: tuple[Case, ...] = (
    ("a@b.co", ("a@b.co", "  A@B.CO ")),
    ("user@example.com", ("user@example.com", "\tUser@Example.COM\n")),
)


def _random_text(
    rng: random.Random, alphabet: str, min_length: int, max_length: int
) -> str:
    """Texto de ``min_length`` a ``max_length`` caracteres de ``alphabet``."""
    return "".join(rng.choices(alphabet, k=rng.randint(min_length, max_length)))


def _random_email(rng: random.Random) -> str:
    """Correo en minúsculas, sin espacios y válido según Req 2.4.

    La parte local tiene de 1 a 20 letras o dígitos. El dominio tiene 1 o 2
    etiquetas de letras o dígitos y una etiqueta final de 2 a 6 letras,
    separadas por puntos, así que contiene un punto y no empieza ni termina
    con punto. El correo más largo tiene 49 caracteres, bajo el límite de 254.
    """
    local_part = _random_text(rng, LETTERS_AND_DIGITS, 1, 20)
    labels = [
        _random_text(rng, LETTERS_AND_DIGITS, 1, 10)
        for _ in range(rng.randint(1, 2))
    ]
    labels.append(_random_text(rng, string.ascii_lowercase, 2, 6))
    return f"{local_part}@{'.'.join(labels)}"


def _pad(rng: random.Random, text: str) -> str:
    """Agrega espacios en blanco al azar al inicio y al final de ``text``.

    Cada lado recibe de 0 a ``MAX_PADDING`` caracteres de ``string.whitespace``
    (espacio, tabulador, salto de línea, retorno de carro, tabulador vertical
    y salto de página), con al menos 1 en total.
    """
    leading = rng.randint(0, MAX_PADDING)
    trailing = rng.randint(0 if leading else 1, MAX_PADDING)
    return (
        "".join(rng.choices(string.whitespace, k=leading))
        + text
        + "".join(rng.choices(string.whitespace, k=trailing))
    )


def _mix_case(rng: random.Random, text: str) -> str:
    """Pasa a mayúscula cada carácter de ``text`` con probabilidad 1/2."""
    return "".join(c.upper() if rng.random() < 0.5 else c for c in text)


def _variations(rng: random.Random, email: str) -> tuple[str, ...]:
    """Variaciones de ``email`` solo en mayúsculas o en espacios extremos.

    Son ``email`` sin cambios (ya normalizado, Req 2.6), ``email`` con
    espacios extremos, ``email`` en mayúsculas y ``MIXED_CASE_VARIATIONS``
    copias con mayúsculas al azar y espacios extremos.
    """
    return (
        email,
        _pad(rng, email),
        email.upper(),
        *(_pad(rng, _mix_case(rng, email)) for _ in range(MIXED_CASE_VARIATIONS)),
    )


def _generate_cases(seed: int, count: int) -> list[Case]:
    """Genera ``count`` correos distintos, cada uno con sus variaciones.

    Omite los correos repetidos y los de las fronteras.
    """
    rng = random.Random(seed)
    seen = {email for email, _ in BOUNDARY_CASES}
    cases: list[Case] = []
    while len(cases) < count:
        email = _random_email(rng)
        if email in seen:
            continue
        seen.add(email)
        cases.append((email, _variations(rng, email)))
    return cases


GENERATED_CASES = _generate_cases(SEED, GENERATED_CASE_COUNT)

EMAIL_CASES = [
    *(
        pytest.param(email, variations, id=f"frontera-{email}")
        for email, variations in BOUNDARY_CASES
    ),
    *(
        pytest.param(email, variations, id=f"generado-{index:03d}-{email}")
        for index, (email, variations) in enumerate(GENERATED_CASES)
    ),
]


# Feature: budgetly-backend, Property 5: Normalización del Correo_Electrónico.
# For any dirección de correo y cualquier variación que difiera solo en
# mayúsculas o en espacios iniciales y finales, Email.normalize SHALL producir
# el mismo valor; y for any correo, Email.normalize(Email.normalize(x)) SHALL
# ser igual a Email.normalize(x).
# **Validates: Requirements 2.5, 2.6**
@pytest.mark.parametrize(("expected_email", "variations"), EMAIL_CASES)
def test_case_and_whitespace_email_variations_normalize_to_same_value_idempotently(
    expected_email: str, variations: tuple[str, ...]
) -> None:
    """Las variaciones dan un mismo correo, que no cambia al normalizarlo otra vez."""
    # Arrange
    expected_values = [expected_email] * len(variations)

    # Act
    normalized = [Email.normalize(variation) for variation in variations]
    normalized_again = [Email.normalize(value) for value in normalized]
    created = [Email.create(variation).value for variation in variations]

    # Assert
    assert normalized == expected_values
    assert normalized_again == normalized
    assert created == expected_values
