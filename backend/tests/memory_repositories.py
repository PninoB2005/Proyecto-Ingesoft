"""Repositorios en memoria para las pruebas de Casos_de_Uso (Req 40.7, 46.1).

Cada clase cumple el ``Protocol`` de ``app.domain.repositories`` con el mismo
comportamiento documentado que la implementación SQLAlchemy:

- ``add`` asigna Identificadores incrementales desde 1 y, salvo en las
  Categorías, ``created_at`` con el reloj inyectado (``Clock.now()``; sin
  reloj, el instante UTC real).
- ``update`` conserva ``id``, ``created_at`` y, en Transacciones y
  Presupuestos, el Propietario (Req 1.7, 13.5).
- Un Correo_Electrónico, Nombre_Normalizado o espacio de Presupuesto repetido
  lanza ``ConflictError`` (Req 3.3, 7.6, 15.6), igual que la eliminación de
  una Categoría referenciada (Req 9.4).
- Un Identificador fuera de 1 a 2^63 − 1 se trata como inexistente (DT13).
- Los listados usan los órdenes de las interfaces.

Guardan y devuelven copias profundas: modificar una entidad devuelta no
cambia el almacenamiento hasta llamar a ``update``, como con una sesión real
tras ``commit``. ``update`` o ``delete`` de una entidad que no está guardada
lanza ``LookupError``, porque indica un error de la prueba o del Caso_de_Uso.

``InMemoryCategoryRepository.is_referenced`` consulta los repositorios de
Transacciones y de Presupuestos que se le asignan en ``transactions`` y
``budgets`` (en el constructor o después). ``create_repositories`` crea los
cuatro repositorios ya conectados y con el mismo reloj.

Ningún repositorio importa SQLAlchemy ni FastAPI.
"""

import copy
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TypeVar

from app.application.exceptions import ConflictError
from app.application.ports import Clock
from app.domain.entities.budget import Budget
from app.domain.entities.category import Category
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.repositories.transaction_repository import TransactionFilters
from app.domain.value_objects.email import Email
from app.domain.value_objects.period import Period

MAX_DB_ID = 2**63 - 1

_T = TypeVar("_T")


def is_valid_db_id(value: object) -> bool:
    """Indica si ``value`` es un ``int`` (no ``bool``) de 1 a 2^63 − 1 (DT13)."""
    return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= MAX_DB_ID


def _copy(entity: _T) -> _T:
    return copy.deepcopy(entity)


class _Store:
    """Base común: reloj, contador de Identificadores y diccionario por ``id``."""

    def __init__(self, clock: Clock | None = None) -> None:
        self.clock = clock
        self._rows: dict[int, object] = {}
        self._next_id = 1

    def _now(self) -> datetime:
        if self.clock is None:
            return datetime.now(timezone.utc)
        return self.clock.now()

    def _take_id(self) -> int:
        new_id = self._next_id
        self._next_id += 1
        return new_id

    def _require_stored(self, entity_id: object) -> object:
        if not is_valid_db_id(entity_id) or entity_id not in self._rows:
            raise LookupError(f"No hay una entidad guardada con id={entity_id!r}.")
        return self._rows[entity_id]

    def __len__(self) -> int:
        return len(self._rows)


class InMemoryUserRepository(_Store):
    """``UserRepository`` en memoria; el Correo_Electrónico es único (Req 3.3)."""

    _rows: dict[int, User]

    def _email_taken(self, email: Email, except_id: int | None) -> bool:
        return any(u.email == email and u.id != except_id for u in self._rows.values())

    def add(self, user: User) -> User:
        if self._email_taken(user.email, None):
            raise ConflictError("Ya existe un usuario con ese correo electrónico.")
        stored = _copy(user)
        stored.id = self._take_id()
        stored.created_at = self._now()
        self._rows[stored.id] = stored
        return _copy(stored)

    def get_by_id(self, user_id: int) -> User | None:
        if not is_valid_db_id(user_id):
            return None
        found = self._rows.get(user_id)
        return None if found is None else _copy(found)

    def get_by_email(self, email: Email) -> User | None:
        for user in self._rows.values():
            if user.email == email:
                return _copy(user)
        return None

    def list_all(self) -> list[User]:
        return [_copy(u) for u in sorted(self._rows.values(), key=lambda u: u.id)]

    def update(self, user: User) -> User:
        current = self._require_stored(user.id)
        if self._email_taken(user.email, user.id):
            raise ConflictError("Ya existe un usuario con ese correo electrónico.")
        stored = _copy(user)
        stored.created_at = current.created_at
        self._rows[stored.id] = stored
        return _copy(stored)


class InMemoryCategoryRepository(_Store):
    """``CategoryRepository`` en memoria; el Nombre_Normalizado es único (Req 7.6).

    ``transactions`` y ``budgets`` son los repositorios que consulta
    ``is_referenced``. Si alguno es ``None``, se considera vacío.
    """

    _rows: dict[int, Category]

    def __init__(
        self,
        clock: Clock | None = None,
        *,
        transactions: "InMemoryTransactionRepository | None" = None,
        budgets: "InMemoryBudgetRepository | None" = None,
    ) -> None:
        super().__init__(clock)
        self.transactions = transactions
        self.budgets = budgets

    def _name_taken(self, normalized: str, except_id: int | None) -> bool:
        return any(
            c.normalized_name == normalized and c.id != except_id
            for c in self._rows.values()
        )

    def add(self, category: Category) -> Category:
        if self._name_taken(category.normalized_name, None):
            raise ConflictError("Ya existe una categoría con ese nombre.")
        stored = _copy(category)
        stored.id = self._take_id()
        self._rows[stored.id] = stored
        return _copy(stored)

    def get_by_id(self, category_id: int) -> Category | None:
        if not is_valid_db_id(category_id):
            return None
        found = self._rows.get(category_id)
        return None if found is None else _copy(found)

    def get_by_normalized_name(self, normalized: str) -> Category | None:
        for category in self._rows.values():
            if category.normalized_name == normalized:
                return _copy(category)
        return None

    def list_all(self) -> list[Category]:
        ordered = sorted(self._rows.values(), key=lambda c: (c.normalized_name, c.id))
        return [_copy(c) for c in ordered]

    def update(self, category: Category) -> Category:
        self._require_stored(category.id)
        if self._name_taken(category.normalized_name, category.id):
            raise ConflictError("Ya existe una categoría con ese nombre.")
        stored = _copy(category)
        self._rows[stored.id] = stored
        return _copy(stored)

    def delete(self, category: Category) -> None:
        self._require_stored(category.id)
        if self.is_referenced(category.id):
            raise ConflictError("La categoría está en uso y no se puede eliminar.")
        del self._rows[category.id]

    def is_referenced(self, category_id: int) -> bool:
        if not is_valid_db_id(category_id):
            return False
        if self.transactions is not None and self.transactions.uses_category(category_id):
            return True
        return self.budgets is not None and self.budgets.uses_category(category_id)


class InMemoryTransactionRepository(_Store):
    """``TransactionRepository`` en memoria, siempre acotado al Propietario."""

    _rows: dict[int, Transaction]

    def add(self, tx: Transaction) -> Transaction:
        stored = _copy(tx)
        stored.id = self._take_id()
        stored.created_at = self._now()
        self._rows[stored.id] = stored
        return _copy(stored)

    def get_for_owner(self, owner_id: int, tx_id: int) -> Transaction | None:
        if not is_valid_db_id(owner_id) or not is_valid_db_id(tx_id):
            return None
        found = self._rows.get(tx_id)
        if found is None or found.owner_id != owner_id:
            return None
        return _copy(found)

    def list_for_owner(self, owner_id: int, filters: TransactionFilters) -> list[Transaction]:
        if not is_valid_db_id(owner_id):
            return []
        if filters.category_id is not None and not is_valid_db_id(filters.category_id):
            return []
        selected = [
            tx for tx in self._rows.values()
            if tx.owner_id == owner_id and _matches(tx, filters)
        ]
        selected.sort(key=lambda tx: (tx.transaction_date, tx.id), reverse=True)
        return [_copy(tx) for tx in selected]

    def update(self, tx: Transaction) -> Transaction:
        current = self._require_stored(tx.id)
        stored = _copy(tx)
        stored.owner_id = current.owner_id
        stored.created_at = current.created_at
        self._rows[stored.id] = stored
        return _copy(stored)

    def delete(self, tx: Transaction) -> None:
        self._require_stored(tx.id)
        del self._rows[tx.id]

    def uses_category(self, category_id: int) -> bool:
        """Indica si alguna Transacción de cualquier Usuario usa la Categoría."""
        return any(tx.category_id == category_id for tx in self._rows.values())


def _matches(tx: Transaction, filters: TransactionFilters) -> bool:
    """Aplica los filtros opcionales; las fechas son inclusivas (D1)."""
    if filters.type is not None and tx.type != filters.type:
        return False
    if filters.category_id is not None and tx.category_id != filters.category_id:
        return False
    if filters.start_date is not None and tx.transaction_date < filters.start_date:
        return False
    if filters.end_date is not None and tx.transaction_date > filters.end_date:
        return False
    return True


class InMemoryBudgetRepository(_Store):
    """``BudgetRepository`` en memoria; un Presupuesto por espacio (Req 15.6, 15.7)."""

    _rows: dict[int, Budget]

    def _slot_taken(self, budget: Budget, except_id: int | None) -> bool:
        return any(
            b.same_slot_as(budget) and b.id != except_id for b in self._rows.values()
        )

    def add(self, budget: Budget) -> Budget:
        if self._slot_taken(budget, None):
            raise ConflictError(
                "Ya existe un presupuesto para esa categoría en ese período."
            )
        stored = _copy(budget)
        stored.id = self._take_id()
        stored.created_at = self._now()
        self._rows[stored.id] = stored
        return _copy(stored)

    def get_for_owner(self, owner_id: int, budget_id: int) -> Budget | None:
        if not is_valid_db_id(owner_id) or not is_valid_db_id(budget_id):
            return None
        found = self._rows.get(budget_id)
        if found is None or found.owner_id != owner_id:
            return None
        return _copy(found)

    def list_for_owner(self, owner_id: int) -> list[Budget]:
        selected = [b for b in self._rows.values() if b.owner_id == owner_id]
        selected.sort(key=lambda b: (-b.period.year, -b.period.month, b.id))
        return [_copy(b) for b in selected]

    def find_slot(self, owner_id: int, category_id: int, period: Period) -> Budget | None:
        if not is_valid_db_id(owner_id) or not is_valid_db_id(category_id):
            return None
        for budget in self._rows.values():
            if (
                budget.owner_id == owner_id
                and budget.category_id == category_id
                and budget.period == period
            ):
                return _copy(budget)
        return None

    def update(self, budget: Budget) -> Budget:
        current = self._require_stored(budget.id)
        stored = _copy(budget)
        stored.owner_id = current.owner_id
        stored.created_at = current.created_at
        if self._slot_taken(stored, stored.id):
            raise ConflictError(
                "Ya existe un presupuesto para esa categoría en ese período."
            )
        self._rows[stored.id] = stored
        return _copy(stored)

    def delete(self, budget: Budget) -> None:
        self._require_stored(budget.id)
        del self._rows[budget.id]

    def uses_category(self, category_id: int) -> bool:
        """Indica si algún Presupuesto de cualquier Usuario usa la Categoría."""
        return any(b.category_id == category_id for b in self._rows.values())


@dataclass
class InMemoryRepositories:
    """Los cuatro repositorios en memoria, con las Categorías ya conectadas."""

    users: InMemoryUserRepository
    categories: InMemoryCategoryRepository
    transactions: InMemoryTransactionRepository
    budgets: InMemoryBudgetRepository


def create_repositories(clock: Clock | None = None) -> InMemoryRepositories:
    """Crea los cuatro repositorios con el mismo reloj.

    ``categories.is_referenced`` consulta ``transactions`` y ``budgets``.
    """
    transactions = InMemoryTransactionRepository(clock)
    budgets = InMemoryBudgetRepository(clock)
    return InMemoryRepositories(
        users=InMemoryUserRepository(clock),
        categories=InMemoryCategoryRepository(
            clock, transactions=transactions, budgets=budgets
        ),
        transactions=transactions,
        budgets=budgets,
    )
