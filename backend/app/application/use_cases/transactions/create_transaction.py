"""Caso_de_Uso CreateTransaction: registrar una Transacción (Req 26.1, 26.2).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import TransactionCommand
from app.application.ports import UnitOfWork
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.exceptions.errors import DomainError
from app.domain.repositories.category_repository import CategoryRepository
from app.domain.repositories.transaction_repository import TransactionRepository
from app.domain.services.category_assignment import ensure_assignable_category
from app.domain.value_objects.money import Money

_MISSING_CATEGORY = "La categoría indicada no existe."


class CreateTransaction:
    """Crea una Transacción del Usuario_Autenticado y la confirma (DT5)."""

    def __init__(
        self,
        transactions: TransactionRepository,
        categories: CategoryRepository,
        uow: UnitOfWork,
    ) -> None:
        self._transactions = transactions
        self._categories = categories
        self._uow = uow

    def execute(self, user: User, command: TransactionCommand) -> Transaction:
        """Crea la Transacción con ``user`` como Propietario (Req 13.3, 13.4).

        Pasos, en orden:

        1. Busca la Categoría por Identificador; si no existe (o el
           Identificador está fuera de rango), lanza ``DomainError`` (Req 11.1).
        2. Exige una Categoría_Activa con ``ensure_assignable_category``
           (``InactiveCategoryError``, Req 11.3).
        3. Envuelve el Monto con ``Money.positive`` (``MoneyError``,
           Req 10.4 a 10.6).
        4. ``Transaction.create`` valida tipo, fecha y descripción
           (Req 11.2, 12.1, 10.9).
        5. ``add`` y ``commit`` (Req 26.2, 41.3).

        Si un paso falla, no se llama a ``add`` ni a ``commit`` y las
        Transacciones persistidas quedan sin cambios (Req 11.6).
        """
        category = self._categories.get_by_id(command.category_id)
        if category is None:
            raise DomainError(_MISSING_CATEGORY)
        ensure_assignable_category(category)
        amount = Money.positive(command.amount)
        tx = Transaction.create(
            owner_id=user.id,
            category=category,
            type=command.type,
            amount=amount,
            transaction_date=command.transaction_date,
            description=command.description,
        )
        created = self._transactions.add(tx)
        self._uow.commit()
        return created
