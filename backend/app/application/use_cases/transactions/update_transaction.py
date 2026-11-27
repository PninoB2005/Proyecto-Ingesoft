"""Caso_de_Uso UpdateTransaction: modificar una Transacción propia (Req 28.1, 28.2).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import TransactionCommand
from app.application.exceptions import NotFoundError
from app.application.ports import UnitOfWork
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.exceptions.errors import DomainError
from app.domain.repositories.category_repository import CategoryRepository
from app.domain.repositories.transaction_repository import TransactionRepository
from app.domain.services.category_assignment import ensure_assignable_category
from app.domain.value_objects.money import Money

_NOT_FOUND = "La transacción solicitada no existe."
_MISSING_CATEGORY = "La categoría indicada no existe."


class UpdateTransaction:
    """Reemplaza los datos de una Transacción del Usuario_Autenticado (DT5)."""

    def __init__(
        self,
        transactions: TransactionRepository,
        categories: CategoryRepository,
        uow: UnitOfWork,
    ) -> None:
        self._transactions = transactions
        self._categories = categories
        self._uow = uow

    def execute(
        self, user: User, tx_id: int, command: TransactionCommand
    ) -> Transaction:
        """Modifica la Transacción ``tx_id`` de ``user`` y la devuelve.

        Pasos, en orden:

        1. ``get_for_owner``; si no existe o es ajena, ``NotFoundError`` antes
           de validar la Categoría (D9, Req 13.6).
        2. Busca la Categoría indicada; si no existe, ``DomainError`` (Req 11.1).
        3. Si la Categoría cambia, exige ``ensure_assignable_category``
           (Req 11.4); si no cambia, acepta la actual aunque esté inactiva
           (Req 11.5).
        4. ``Money.positive`` (Req 10.4 a 10.6) y ``Transaction.update``, que
           conserva Identificador, Propietario y Fecha_de_Creación (Req 13.5).
        5. ``update`` y ``commit`` (Req 28.1, 28.2).

        Si un paso falla, no se llama a ``update`` ni a ``commit`` (Req 11.6).
        """
        tx = self._transactions.get_for_owner(user.id, tx_id)
        if tx is None:
            raise NotFoundError(_NOT_FOUND)
        category = self._categories.get_by_id(command.category_id)
        if category is None:
            raise DomainError(_MISSING_CATEGORY)
        if command.category_id != tx.category_id:
            ensure_assignable_category(category)
        amount = Money.positive(command.amount)
        tx.update(
            category=category,
            type=command.type,
            amount=amount,
            transaction_date=command.transaction_date,
            description=command.description,
        )
        updated = self._transactions.update(tx)
        self._uow.commit()
        return updated
