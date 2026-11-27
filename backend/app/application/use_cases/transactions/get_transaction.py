"""Caso_de_Uso GetTransaction: consultar una Transacción propia (Req 26.6, 26.7).

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.exceptions import NotFoundError
from app.domain.entities.transaction import Transaction
from app.domain.entities.user import User
from app.domain.repositories.transaction_repository import TransactionRepository

_NOT_FOUND = "La transacción solicitada no existe."


class GetTransaction:
    """Devuelve una Transacción del Usuario_Autenticado."""

    def __init__(self, transactions: TransactionRepository) -> None:
        self._transactions = transactions

    def execute(self, user: User, tx_id: int) -> Transaction:
        """Devuelve la Transacción ``tx_id`` de ``user``.

        Lanza ``NotFoundError`` si no existe o es un Recurso_Ajeno: ambos casos
        son indistinguibles (D9, Req 13.6, 26.7).
        """
        tx = self._transactions.get_for_owner(user.id, tx_id)
        if tx is None:
            raise NotFoundError(_NOT_FOUND)
        return tx
