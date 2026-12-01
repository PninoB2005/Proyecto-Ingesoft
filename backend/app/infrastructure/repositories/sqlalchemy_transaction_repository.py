"""Repositorio SQLAlchemy de Transacciones (Req 40.2, 41.1).

Implementa ``TransactionRepository`` sobre la ``Session`` de la solicitud.
Toda lectura filtra por Propietario (D9): ``get_for_owner`` busca por
Identificador y Propietario en una sola consulta, de modo que una Transacción
ajena y una inexistente dan el mismo resultado (Req 13.6, 13.7). ``add`` y
``update`` hacen ``flush`` sin ``commit`` (DT5). Un Identificador fuera de
rango devuelve ``None`` o una lista vacía sin consultar (DT13, Req 27.10).
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain.entities.transaction import Transaction
from app.domain.repositories.transaction_repository import TransactionFilters
from app.infrastructure.models.transaction import TransactionModel
from app.infrastructure.repositories.ids import is_valid_db_id
from app.infrastructure.repositories.mappers import (
    transaction_to_entity,
    transaction_to_model,
)


class SqlAlchemyTransactionRepository:
    """Persistencia de Transacciones, siempre acotada al Propietario."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, tx: Transaction) -> Transaction:
        """Persiste una Transacción nueva con ``flush`` (DT5)."""
        model = transaction_to_model(tx)
        self._session.add(model)
        self._session.flush()
        return transaction_to_entity(model)

    def get_for_owner(self, owner_id: int, tx_id: int) -> Transaction | None:
        """Devuelve la Transacción si pertenece a ``owner_id`` (D9, DT13)."""
        if not is_valid_db_id(tx_id):
            return None
        stmt = select(TransactionModel).where(
            TransactionModel.id == tx_id,
            TransactionModel.owner_id == owner_id,
        )
        model = self._session.scalars(stmt).first()
        return None if model is None else transaction_to_entity(model)

    def list_for_owner(
        self, owner_id: int, filters: TransactionFilters
    ) -> list[Transaction]:
        """Devuelve las Transacciones de ``owner_id`` que cumplen ``filters``.

        Fechas inclusivas (D1). Orden por ``transaction_date`` descendente y
        luego ``id`` descendente (Req 26.5). Un ``category_id`` fuera de rango
        produce una lista vacía (Req 27.10, DT13).
        """
        if filters.category_id is not None and not is_valid_db_id(filters.category_id):
            return []
        stmt = select(TransactionModel).where(TransactionModel.owner_id == owner_id)
        if filters.type is not None:
            stmt = stmt.where(TransactionModel.type == filters.type.value)
        if filters.category_id is not None:
            stmt = stmt.where(TransactionModel.category_id == filters.category_id)
        if filters.start_date is not None:
            stmt = stmt.where(TransactionModel.transaction_date >= filters.start_date)
        if filters.end_date is not None:
            stmt = stmt.where(TransactionModel.transaction_date <= filters.end_date)
        stmt = stmt.order_by(
            TransactionModel.transaction_date.desc(), TransactionModel.id.desc()
        )
        return [transaction_to_entity(model) for model in self._session.scalars(stmt)]

    def update(self, tx: Transaction) -> Transaction:
        """Persiste los cambios de una Transacción con ``flush`` (DT5, Req 13.5)."""
        model = self._session.get(TransactionModel, tx.id)
        if model is None:
            raise ValueError("La transacción que se intenta actualizar no existe.")
        transaction_to_model(tx, model)
        self._session.flush()
        return transaction_to_entity(model)

    def delete(self, tx: Transaction) -> None:
        """Elimina la Transacción con ``flush`` (DT5)."""
        model = self._session.get(TransactionModel, tx.id)
        if model is None:
            return
        self._session.delete(model)
        self._session.flush()
