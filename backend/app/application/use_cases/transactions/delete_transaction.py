"""Caso_de_Uso DeleteTransaction: eliminar una Transacción propia (Req 28.4, 28.5).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.exceptions import NotFoundError
from app.application.ports import UnitOfWork
from app.domain.entities.user import User
from app.domain.repositories.transaction_repository import TransactionRepository

_NOT_FOUND = "La transacción solicitada no existe."


class DeleteTransaction:
    """Elimina una Transacción del Usuario_Autenticado y lo confirma (DT5)."""

    def __init__(self, transactions: TransactionRepository, uow: UnitOfWork) -> None:
        self._transactions = transactions
        self._uow = uow

    def execute(self, user: User, tx_id: int) -> None:
        """Elimina la Transacción ``tx_id`` de ``user`` (Req 28.4).

        Lanza ``NotFoundError`` sin eliminar nada si no existe o es un
        Recurso_Ajeno (D9, Req 13.6, 28.5). Si existe, ``delete`` y ``commit``.
        """
        tx = self._transactions.get_for_owner(user.id, tx_id)
        if tx is None:
            raise NotFoundError(_NOT_FOUND)
        self._transactions.delete(tx)
        self._uow.commit()
