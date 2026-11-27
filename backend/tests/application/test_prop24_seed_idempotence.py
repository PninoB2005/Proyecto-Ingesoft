"""Prueba de la Property 24: la carga de Categorías_Iniciales es idempotente.

Usa los repositorios en memoria de ``tests.memory_repositories`` (Req 46.1).
Cada caso construye dos repositorios independientes con el mismo estado
previo: sobre uno ejecuta ``SeedInitialCategories`` N veces y sobre el otro
una sola vez, y compara los conjuntos finales de Categorías. También
comprueba que las Categorías previas no cambian (Req 44.4) y que
``CreateInitialAdmin`` ejecutado N veces deja exactamente un Usuario con el
Correo_Electrónico indicado (Req 25.5, 25.7).

Los casos generados usan ``random.Random`` con semilla fija, sin Hypothesis.
"""

import random
from dataclasses import dataclass
from datetime import date

import pytest

from app.application.dto import CategorySeed
from app.application.use_cases.auth.create_initial_admin import CreateInitialAdmin
from app.application.use_cases.categories.seed_initial_categories import (
    SeedInitialCategories,
)
from app.domain.entities.category import Category
from app.domain.entities.user import User
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import MovementType, Role
from tests.fakes import FakePasswordHasher, FakeUnitOfWork, FixedClock
from tests.memory_repositories import (
    InMemoryCategoryRepository,
    InMemoryUserRepository,
    create_repositories,
)

# Feature: budgetly-backend, Property 24: For any número de ejecuciones de la
# Utilidad_de_Inicialización sobre la misma Base_de_Datos, el conjunto de
# Categorías resultante SHALL ser igual al de una única ejecución.

SEED = 20240424
GENERATED_CASES = 120
TODAY = date(2024, 5, 15)
_LETTERS = "abcdefghijklmnopqrstuvwxyzáéíóúñ"
_SPACES = ["", " ", "  ", "\t", " \t "]
ADMIN_NAME = "Administradora"
ADMIN_EMAIL = "admin@budgetly.test"
ADMIN_PASSWORD = "clave-segura-123"


@dataclass(frozen=True)
class PreviousCategory:
    """Categoría que ya existe en la Base_de_Datos antes de la carga."""

    name: str
    type: MovementType
    description: str | None
    is_active: bool


@dataclass(frozen=True)
class PreviousUser:
    """Usuario que ya existe en la Base_de_Datos antes de crear el administrador."""

    name: str
    email: str
    role: Role
    is_active: bool


@dataclass(frozen=True)
class SeedCase:
    """Datos de un caso: semillas, estado previo y número de ejecuciones."""

    seeds: tuple[CategorySeed, ...]
    previous: tuple[PreviousCategory, ...]
    previous_users: tuple[PreviousUser, ...]
    runs: int


def _random_base_name(rng: random.Random) -> str:
    """Nombre base en minúsculas de 1 a 12 letras ASCII o ``áéíóúñ``."""
    return "".join(rng.choice(_LETTERS) for _ in range(rng.randint(1, 12)))


def _vary(rng: random.Random, base: str) -> str:
    """Aplica mayúsculas aleatorias y espacios extremos a ``base``."""
    letters = "".join(ch.upper() if rng.random() < 0.5 else ch for ch in base)
    return rng.choice(_SPACES) + letters + rng.choice(_SPACES)


def _random_description(rng: random.Random) -> str | None:
    """Descripción ``None`` o un texto corto no vacío."""
    if rng.random() < 0.4:
        return None
    return "Descripción " + _random_base_name(rng)


def _random_case(rng: random.Random) -> SeedCase:
    """Genera semillas con variaciones, un estado previo y N de 1 a 5."""
    pool = sorted({_random_base_name(rng) for _ in range(rng.randint(1, 10))})
    seeds = tuple(
        CategorySeed(
            name=_vary(rng, rng.choice(pool)),
            type=rng.choice(list(MovementType)),
            description=_random_description(rng),
        )
        for _ in range(rng.randint(0, 12))
    )
    matching = [b for b in pool if rng.random() < 0.4]
    unrelated = {_random_base_name(rng) for _ in range(rng.randint(0, 4))}
    previous_bases = sorted(set(matching) | (unrelated - set(pool)))
    rng.shuffle(previous_bases)
    previous = tuple(
        PreviousCategory(
            name=_vary(rng, base).strip(),
            type=rng.choice(list(MovementType)),
            description=_random_description(rng),
            is_active=rng.random() < 0.5,
        )
        for base in previous_bases
    )
    previous_users: list[PreviousUser] = []
    if rng.random() < 0.3:
        previous_users.append(
            PreviousUser("Otra persona", "otra@budgetly.test", Role.USER, True)
        )
    if rng.random() < 0.4:
        previous_users.append(
            PreviousUser(
                "Dueña previa",
                _vary(rng, ADMIN_EMAIL),
                rng.choice(list(Role)),
                rng.random() < 0.5,
            )
        )
    rng.shuffle(previous_users)
    return SeedCase(seeds, previous, tuple(previous_users), rng.randint(1, 5))


def _generated_cases() -> list[SeedCase]:
    rng = random.Random(SEED)
    return [_random_case(rng) for _ in range(GENERATED_CASES)]


_CATALOG = (
    CategorySeed("Salario", MovementType.INGRESO, "Pago mensual"),
    CategorySeed("Comida", MovementType.GASTO, None),
    CategorySeed("Transporte", MovementType.GASTO, "Bus y taxi"),
)

BOUNDARY_CASES = {
    "empty_database": SeedCase(_CATALOG, (), (), 3),
    "all_seeds_already_exist": SeedCase(
        _CATALOG,
        (
            PreviousCategory("SALARIO", MovementType.INGRESO, None, True),
            PreviousCategory("comida", MovementType.GASTO, "Otra", True),
            PreviousCategory("Transporte", MovementType.GASTO, None, True),
        ),
        (PreviousUser("Admin previa", ADMIN_EMAIL, Role.ADMIN, True),),
        4,
    ),
    "one_existing_with_other_type_and_inactive": SeedCase(
        _CATALOG,
        (PreviousCategory("Comida", MovementType.INGRESO, "Vieja", False),),
        (PreviousUser("Usuaria", " ADMIN@Budgetly.test ", Role.USER, False),),
        2,
    ),
}


def _categories_with_previous(case: SeedCase) -> InMemoryCategoryRepository:
    """Crea un repositorio nuevo de Categorías con el estado previo del caso."""
    categories = create_repositories(FixedClock(TODAY)).categories
    for prev in case.previous:
        categories.add(
            Category(
                id=None,
                name=CategoryName.create(prev.name),
                type=prev.type,
                description=prev.description,
                is_active=prev.is_active,
            )
        )
    return categories


def _users_with_previous(case: SeedCase) -> InMemoryUserRepository:
    """Crea un repositorio nuevo de Usuarios con los Usuarios previos del caso."""
    users = create_repositories(FixedClock(TODAY)).users
    for prev in case.previous_users:
        users.add(
            User(
                id=None,
                name=prev.name,
                email=Email.create(prev.email),
                password_hash="fake$previo",
                role=prev.role,
                is_active=prev.is_active,
                created_at=None,
            )
        )
    return users


def _snapshot(categories: InMemoryCategoryRepository) -> list[tuple]:
    """Identificador, nombre, tipo, descripción e ``is_active`` de cada Categoría."""
    return sorted(
        (c.id, c.name.value, c.type, c.description, c.is_active)
        for c in categories.list_all()
    )


def _user_snapshot(user: User) -> tuple:
    return (
        user.id, user.name, user.email, user.password_hash,
        user.role, user.is_active, user.created_at,
    )


_ALL_CASES = [pytest.param(c, id=k) for k, c in BOUNDARY_CASES.items()] + [
    pytest.param(c, id=f"generated-{i}") for i, c in enumerate(_generated_cases())
]


@pytest.mark.parametrize("case", _ALL_CASES)
def test_seeding_n_times_leaves_same_categories_as_one_run_and_keeps_previous(
    case: SeedCase,
):
    # Arrange
    repeated = _categories_with_previous(case)
    single = _categories_with_previous(case)
    previous_snapshot = _snapshot(repeated)

    # Act
    for _ in range(case.runs):
        SeedInitialCategories(repeated, FakeUnitOfWork()).execute(case.seeds)
    SeedInitialCategories(single, FakeUnitOfWork()).execute(case.seeds)

    # Assert
    final_snapshot = _snapshot(repeated)
    assert final_snapshot == _snapshot(single)
    assert set(previous_snapshot) <= set(final_snapshot)
    final_names = {CategoryName.normalize(row[1]) for row in final_snapshot}
    assert {CategoryName.normalize(s.name) for s in case.seeds} <= final_names
    assert len(final_names) == len(final_snapshot)
    new_rows = set(final_snapshot) - set(previous_snapshot)
    assert all(row[4] is True for row in new_rows)


@pytest.mark.parametrize("case", _ALL_CASES)
def test_create_initial_admin_n_times_leaves_exactly_one_user_with_that_email(
    case: SeedCase,
):
    # Arrange
    users = _users_with_previous(case)
    email = Email.create(ADMIN_EMAIL)
    before = users.get_by_email(email)
    others_before = [_user_snapshot(u) for u in users.list_all() if u.email != email]
    use_case = CreateInitialAdmin(users, FakePasswordHasher(), FakeUnitOfWork())

    # Act
    results = [
        use_case.execute(ADMIN_NAME, ADMIN_EMAIL, ADMIN_PASSWORD)
        for _ in range(case.runs)
    ]

    # Assert
    matching = [u for u in users.list_all() if u.email == email]
    assert len(matching) == 1
    assert results[1:] == [False] * (case.runs - 1)
    assert [_user_snapshot(u) for u in users.list_all() if u.email != email] == (
        others_before
    )
    if before is not None:
        assert results[0] is False
        assert _user_snapshot(matching[0]) == _user_snapshot(before)
    else:
        assert results[0] is True
        assert matching[0].role is Role.ADMIN
        assert matching[0].is_active is True
