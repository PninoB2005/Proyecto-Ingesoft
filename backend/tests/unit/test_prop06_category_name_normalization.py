"""Property 6: normalización del Nombre de Categoría (Req 7.1, 7.2).

El Backend detecta Categorías duplicadas comparando su Nombre_Normalizado: el
nombre sin espacios iniciales ni finales y con todas las letras en minúsculas.
La prueba comprueba que ``CategoryName.normalize`` da el mismo
Nombre_Normalizado a todas las variaciones de un nombre que solo difieren en
mayúsculas o en espacios extremos (Req 7.1), que el ``value`` que guarda
``CategoryName.create`` se normaliza a ese mismo valor y que normalizar un
Nombre_Normalizado lo deja idéntico (Req 7.2).

Sin biblioteca de PBT (DT14): una sola prueba parametrizada con los casos de
frontera de la tarea 2.7 y con 100 nombres deterministas generados con
``random.Random`` de semilla fija.
"""

import random
import string

import pytest

from app.domain.value_objects.category_name import CategoryName

SEED = 20260406
GENERATED_CASE_COUNT = 100
# Variaciones con mayúsculas al azar por cada nombre generado, además del
# nombre tal cual y del nombre todo en mayúsculas.
RANDOM_CASE_VARIATIONS = 3

# Longitud máxima del nombre de Req 6.5, escrita aquí para no depender de
# ``CategoryName.MAX_LENGTH``.
MAX_NAME_LENGTH = 50

# Letras de los nombres generados: las ASCII y las vocales con tilde y la eñe
# del español. Cada una pasa a mayúscula y vuelve a minúscula sin cambiar la
# longitud del texto, así que toda variación sigue teniendo de 1 a 50
# caracteres tras recortar sus espacios extremos.
LOWERCASE_LETTERS = string.ascii_lowercase + "áéíóúñ"
# Espacios extremos de las variaciones; ``str.strip`` los elimina todos.
EDGE_WHITESPACE = " \t\n\r"
MAX_EDGE_WHITESPACE = 3
INNER_SPACE_RATIO = 0.15
UPPERCASE_RATIO = 0.5

# Fronteras de la tarea 2.7 como (variaciones, Nombre_Normalizado esperado).
# "Comida", " COMIDA " y "comida" son el mismo nombre. "Educación" se prueba
# además en mayúsculas, para que la Ó pase a ó, y ya normalizado.
BOUNDARY_CASES = (
    (("Comida", " COMIDA ", "comida"), "comida"),
    (("Educación", "\tEDUCACIÓN\n", "educación"), "educación"),
)


def _normalized_name(rng: random.Random, length: int) -> str:
    """Genera un Nombre_Normalizado de ``length`` caracteres.

    Usa solo minúsculas de ``LOWERCASE_LETTERS`` y espacios internos simples:
    un espacio nunca va al principio, al final ni junto a otro espacio.
    """
    chars: list[str] = []
    for index in range(length):
        inner = 0 < index < length - 1
        if inner and chars[-1] != " " and rng.random() < INNER_SPACE_RATIO:
            chars.append(" ")
        else:
            chars.append(rng.choice(LOWERCASE_LETTERS))
    return "".join(chars)


def _random_case(rng: random.Random, name: str) -> str:
    """Pasa cada letra de ``name`` a mayúscula con probabilidad 1/2."""
    return "".join(
        char.upper() if rng.random() < UPPERCASE_RATIO else char for char in name
    )


def _edge_whitespace(rng: random.Random) -> str:
    """Devuelve de 0 a ``MAX_EDGE_WHITESPACE`` espacios extremos al azar."""
    size = rng.randint(0, MAX_EDGE_WHITESPACE)
    return "".join(rng.choice(EDGE_WHITESPACE) for _ in range(size))


def _variations(rng: random.Random, name: str) -> tuple[str, ...]:
    """Variaciones de ``name`` que solo difieren en mayúsculas y espacios extremos.

    La primera es ``name`` tal cual, que ya es un Nombre_Normalizado (Req 7.2).
    La segunda va toda en mayúsculas y las ``RANDOM_CASE_VARIATIONS`` siguientes
    llevan mayúsculas al azar. Esas variaciones reciben además de 0 a
    ``MAX_EDGE_WHITESPACE`` espacios extremos al azar a cada lado.
    """
    cased = [name.upper()]
    cased += [_random_case(rng, name) for _ in range(RANDOM_CASE_VARIATIONS)]
    padded = [_edge_whitespace(rng) + text + _edge_whitespace(rng) for text in cased]
    return (name, *padded)


def _generate_cases(seed: int, count: int) -> list[tuple[tuple[str, ...], str]]:
    """Genera ``count`` nombres distintos como (variaciones, Nombre_Normalizado).

    La longitud del nombre recorre de 1 a ``MAX_NAME_LENGTH`` y vuelve a
    empezar, de modo que 100 casos cubren dos veces cada longitud válida,
    incluidas las fronteras 1 y 50. El Nombre_Normalizado esperado se arma
    directamente con minúsculas, sin llamar a ``str.lower``. Se omiten las
    fronteras y los nombres repetidos.
    """
    rng = random.Random(seed)
    seen = {expected for _, expected in BOUNDARY_CASES}
    cases: list[tuple[tuple[str, ...], str]] = []
    while len(cases) < count:
        length = 1 + len(cases) % MAX_NAME_LENGTH
        name = _normalized_name(rng, length)
        if name in seen:
            continue
        seen.add(name)
        cases.append((_variations(rng, name), name))
    return cases


GENERATED_CASES = _generate_cases(SEED, GENERATED_CASE_COUNT)

NORMALIZATION_CASES = [
    *(
        pytest.param(variations, expected, id=f"frontera-{expected}")
        for variations, expected in BOUNDARY_CASES
    ),
    *(
        pytest.param(
            variations,
            expected,
            id=f"generado-{index:03d}-longitud-{len(expected):02d}",
        )
        for index, (variations, expected) in enumerate(GENERATED_CASES)
    ),
]


# Feature: budgetly-backend, Property 6: Normalización del Nombre de Categoría
# For any nombre de Categoría y cualquier variación que difiera solo en
# mayúsculas o en espacios iniciales y finales, CategoryName.normalize SHALL
# producir el mismo Nombre_Normalizado; y for any nombre, la normalización
# SHALL ser idempotente.
# **Validates: Requirements 7.1, 7.2**
@pytest.mark.parametrize(("variations", "expected"), NORMALIZATION_CASES)
def test_normalize_maps_case_and_edge_space_variations_to_same_idempotent_name(
    variations: tuple[str, ...], expected: str
) -> None:
    """Las variaciones de un nombre comparten un Nombre_Normalizado idempotente."""
    # Arrange
    expected_names = [expected] * len(variations)

    # Act
    normalized = [CategoryName.normalize(variation) for variation in variations]
    created_values = [CategoryName.create(variation).value for variation in variations]
    normalized_created = [CategoryName.normalize(value) for value in created_values]
    normalized_twice = [CategoryName.normalize(name) for name in normalized]

    # Assert
    assert normalized == expected_names
    assert normalized_created == expected_names
    assert normalized_twice == normalized
