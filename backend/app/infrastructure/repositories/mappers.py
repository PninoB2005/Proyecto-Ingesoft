"""Conversión entre entidades del Dominio y modelos ORM (Req 39.4, 39.5).

Único lugar donde ocurre la conversión en ambos sentidos. ``*_to_entity``
construye la entidad del Dominio desde una fila leída; ``*_to_model`` vuelca
una entidad sobre un modelo nuevo o sobre una fila existente (``row``) para
actualizarla. Al actualizar, ``created_at`` no se toca, de modo que conserva
el instante del ``INSERT`` original (Req 1.7).

Los modelos guardan ``type`` y ``role`` como texto y ``amount``/``limit`` como
``Money`` gracias al tipo de columna ``MoneyCents`` (DT1); las entidades usan
los objetos de valor del Dominio. Este módulo pertenece a infraestructura, así
que puede importar ``app.domain`` y ``app.infrastructure`` (Req 39.5).
"""

from app.domain.entities.budget import Budget
from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.email import Email
from app.domain.value_objects.enums import MovementType, Role
from app.domain.value_objects.money import Money
from app.domain.value_objects.period import Period
from app.infrastructure.models.budget import BudgetModel
from app.infrastructure.models.category import CategoryModel
from app.infrastructure.models.transaction import TransactionModel
from app.infrastructure.models.user import UserModel


# --- User ---------------------------------------------------------------

def user_to_entity(row: UserModel) -> User:
    """Construye un ``User`` desde una fila ``users``."""
    return User(
        id=row.id,
        name=row.name,
        email=Email(row.email),
        password_hash=row.password_hash,
        role=Role(row.role),
        is_active=row.is_active,
        created_at=row.created_at,
    )


def user_to_model(user: User, row: UserModel | None = None) -> UserModel:
    """Vuelca un ``User`` sobre un ``UserModel`` nuevo o existente.

    Al actualizar (``row`` dado) no se modifican ``id`` ni ``created_at``
    (Req 1.7).
    """
    model = UserModel() if row is None else row
    model.name = user.name
    model.email = user.email.value
    model.password_hash = user.password_hash
    model.role = user.role.value
    model.is_active = user.is_active
    if row is None and user.created_at is not None:
        model.created_at = user.created_at
    return model


# --- Category -----------------------------------------------------------

def category_to_entity(row: CategoryModel) -> Category:
    """Construye un ``Category`` desde una fila ``categories``."""
    return Category(
        id=row.id,
        name=CategoryName(row.name),
        type=MovementType(row.type),
        description=row.description,
        is_active=row.is_active,
    )


def category_to_model(
    category: Category, row: CategoryModel | None = None
) -> CategoryModel:
    """Vuelca un ``Category`` sobre un ``CategoryModel`` nuevo o existente.

    ``normalized_name`` se materializa desde el nombre (Req 7.7).
    """
    model = CategoryModel() if row is None else row
    model.name = category.name.value
    model.normalized_name = category.normalized_name
    model.type = category.type.value
    model.description = category.description
    model.is_active = category.is_active
    return model


# --- Transaction --------------------------------------------------------

def transaction_to_entity(row: TransactionModel) -> Transaction:
    """Construye un ``Transaction`` desde una fila ``transactions``.

    ``amount_cents`` ya es un ``Money`` por el tipo de columna ``MoneyCents``.
    """
    return Transaction(
        id=row.id,
        owner_id=row.owner_id,
        category_id=row.category_id,
        type=MovementType(row.type),
        amount=row.amount_cents,
        transaction_date=row.transaction_date,
        description=row.description,
        created_at=row.created_at,
    )


def transaction_to_model(
    tx: Transaction, row: TransactionModel | None = None
) -> TransactionModel:
    """Vuelca un ``Transaction`` sobre un ``TransactionModel`` nuevo o existente.

    Al actualizar (``row`` dado) no se modifican ``id``, ``owner_id`` ni
    ``created_at`` (Req 13.5, 1.7).
    """
    model = TransactionModel() if row is None else row
    if row is None:
        model.owner_id = tx.owner_id
        if tx.created_at is not None:
            model.created_at = tx.created_at
    model.category_id = tx.category_id
    model.type = tx.type.value
    model.amount_cents = tx.amount
    model.transaction_date = tx.transaction_date
    model.description = tx.description
    return model


# --- Budget -------------------------------------------------------------

def budget_to_entity(row: BudgetModel) -> Budget:
    """Construye un ``Budget`` desde una fila ``budgets``.

    ``limit_cents`` ya es un ``Money`` por el tipo de columna ``MoneyCents``.
    """
    return Budget(
        id=row.id,
        owner_id=row.owner_id,
        category_id=row.category_id,
        limit=row.limit_cents,
        period=Period(month=row.month, year=row.year),
        created_at=row.created_at,
    )


def budget_to_model(budget: Budget, row: BudgetModel | None = None) -> BudgetModel:
    """Vuelca un ``Budget`` sobre un ``BudgetModel`` nuevo o existente.

    Al actualizar (``row`` dado) no se modifican ``id``, ``owner_id`` ni
    ``created_at`` (Req 13.5, 1.7).
    """
    model = BudgetModel() if row is None else row
    if row is None:
        model.owner_id = budget.owner_id
        if budget.created_at is not None:
            model.created_at = budget.created_at
    model.category_id = budget.category_id
    model.limit_cents = budget.limit
    model.month = budget.period.month
    model.year = budget.period.year
    return model
