"""Utilidad_de_Inicialización de Budgetly (Req 44, 25).

Se ejecuta con ``python -m app.cli.init_data`` desde ``backend/`` (Req 44.1).
Carga las Categorías_Iniciales de forma idempotente (Req 44.3 a 44.6) y, si
están presentes las variables ``INITIAL_ADMIN_*``, crea el administrador
inicial (Req 25.2, 5.3). Nunca imprime ni registra ``INITIAL_ADMIN_PASSWORD``
(Req 25.8).

``run_init`` recibe la fábrica de sesiones, la Configuración del administrador,
el ``PasswordHasher`` y una función de salida (``print`` por defecto), de modo
que las pruebas puedan inyectar dobles y capturar la salida. Devuelve el código
de salida del proceso: 0 si todo salió bien, 1 si falta migrar la
Base_de_Datos o si un valor del administrador es inválido.
"""

import sys
from collections.abc import Callable

from sqlalchemy import inspect
from sqlalchemy.orm import Session, sessionmaker

from app.application.dto import CategorySeed
from app.application.use_cases.auth.create_initial_admin import CreateInitialAdmin
from app.application.use_cases.categories.seed_initial_categories import (
    SeedInitialCategories,
)
from app.core.config import InitialAdminSettings, load_settings
from app.core.security import Argon2PasswordHasher
from app.domain.exceptions.errors import EmailError, PasswordPolicyError, UserNameError
from app.domain.value_objects.enums import MovementType
from app.infrastructure.database.engine import (
    create_engine_from_settings,
    create_session_factory,
)
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.infrastructure.repositories.sqlalchemy_category_repository import (
    SqlAlchemyCategoryRepository,
)
from app.infrastructure.repositories.sqlalchemy_user_repository import (
    SqlAlchemyUserRepository,
)

# Al menos 2 semillas INGRESO y 5 GASTO, con Nombre_Normalizado distintos (Req 44.2).
INITIAL_CATEGORIES: tuple[CategorySeed, ...] = (
    CategorySeed("Salario", MovementType.INGRESO, "Ingreso por trabajo"),
    CategorySeed("Ingresos extra", MovementType.INGRESO, "Otros ingresos"),
    CategorySeed("Alimentación", MovementType.GASTO, "Comida y mercado"),
    CategorySeed("Transporte", MovementType.GASTO, "Movilidad y transporte"),
    CategorySeed("Vivienda", MovementType.GASTO, "Arriendo y vivienda"),
    CategorySeed("Servicios", MovementType.GASTO, "Servicios públicos"),
    CategorySeed("Salud", MovementType.GASTO, "Salud y medicina"),
)

Output = Callable[[str], None]

# Mensaje por tipo de error del administrador, con la variable que lo origina.
_ADMIN_FIELD_MESSAGES: dict[type[Exception], str] = {
    PasswordPolicyError: (
        "La variable INITIAL_ADMIN_PASSWORD no cumple la política de contraseñas."
    ),
    EmailError: "La variable INITIAL_ADMIN_EMAIL no es un correo electrónico válido.",
    UserNameError: "La variable INITIAL_ADMIN_NAME no es un nombre válido.",
}


def _database_is_migrated(session: Session) -> bool:
    """Indica si existe la tabla ``alembic_version`` (Base_de_Datos migrada, Req 44.7)."""
    return inspect(session.get_bind()).has_table("alembic_version")


def _seed_categories(session: Session, out: Output) -> None:
    """Carga las Categorías_Iniciales e informa los conteos (Req 44.3 a 44.6)."""
    categories = SqlAlchemyCategoryRepository(session)
    uow = SqlAlchemyUnitOfWork(session)
    result = SeedInitialCategories(categories, uow).execute(INITIAL_CATEGORIES)
    out(
        f"Categorías: {result.created} creada(s), {result.kept} conservada(s)."
    )


def _create_admin(
    session: Session, admin: InitialAdminSettings, hasher, out: Output
) -> int:
    """Crea el administrador inicial si sus variables están completas (Req 25).

    Devuelve 0 si lo creó, lo conservó o lo omitió por falta de variables, y 1
    si un valor es inválido (Req 25.3, 25.4).
    """
    missing = [
        name
        for name, value in (
            ("INITIAL_ADMIN_NAME", admin.initial_admin_name),
            ("INITIAL_ADMIN_EMAIL", admin.initial_admin_email),
            ("INITIAL_ADMIN_PASSWORD", admin.initial_admin_password),
        )
        if not value
    ]
    if missing:
        out(
            "Administrador inicial omitido: faltan las variables "
            + ", ".join(missing)
            + "."
        )
        return 0

    users = SqlAlchemyUserRepository(session)
    uow = SqlAlchemyUnitOfWork(session)
    use_case = CreateInitialAdmin(users, hasher, uow)
    try:
        created = use_case.execute(
            name=admin.initial_admin_name,
            email=admin.initial_admin_email,
            password=admin.initial_admin_password,
        )
    except (PasswordPolicyError, EmailError, UserNameError) as error:
        out(_ADMIN_FIELD_MESSAGES[type(error)])
        return 1

    if created:
        out("Administrador inicial creado.")
    else:
        out("Administrador inicial: el correo electrónico ya está registrado.")
    return 0


def run_init(
    session_factory: sessionmaker[Session],
    admin_settings: InitialAdminSettings,
    hasher,
    out: Output = print,
) -> int:
    """Ejecuta la inicialización y devuelve el código de salida (Req 44).

    Si la Base_de_Datos no está migrada, informa que debe ejecutarse
    ``alembic upgrade head`` y devuelve 1 (Req 44.7).
    """
    with session_factory() as session:
        if not _database_is_migrated(session):
            out(
                "La base de datos no está migrada. Ejecute 'alembic upgrade head' "
                "antes de inicializar los datos."
            )
            return 1
        _seed_categories(session, out)
        return _create_admin(session, admin_settings, hasher, out)


def main() -> None:
    """Punto de entrada de ``python -m app.cli.init_data`` (Req 44.1)."""
    settings = load_settings()
    admin_settings = InitialAdminSettings()
    engine = create_engine_from_settings(settings)
    session_factory = create_session_factory(engine)
    hasher = Argon2PasswordHasher()
    sys.exit(run_init(session_factory, admin_settings, hasher))


if __name__ == "__main__":
    main()
