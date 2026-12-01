"""Repositorio SQLAlchemy de Presupuestos (Req 40.2, 41.1).

Implementa ``BudgetRepository`` sobre la ``Session`` de la solicitud. Toda
lectura filtra por Propietario (D9): ``get_for_owner`` busca por Identificador
y Propietario en una sola consulta (Req 13.6, 29.9). ``add`` y ``update`` hacen
``flush`` sin ``commit`` (DT5). La violación de
``uq_budget_owner_category_period`` se traduce a ``ConflictError`` (Req 15.6).
Un Identificador fuera de rango devuelve ``None`` sin consultar (DT13).
"""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.exceptions import ConflictError
from app.domain.entities.budget import Budget
from app.domain.value_objects.period import Period
from app.infrastructure.models.budget import BudgetModel
from app.infrastructure.repositories.ids import is_valid_db_id
from app.infrastructure.repositories.mappers import budget_to_entity, budget_to_model

_DUPLICATE_CONFLICT = (
    "Ya existe un presupuesto para esa categoría y período."
)


class SqlAlchemyBudgetRepository:
    """Persistencia de Presupuestos, siempre acotada al Propietario."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, budget: Budget) -> Budget:
        """Persiste un Presupuesto nuevo con ``flush`` (DT5, Req 15.6)."""
        model = budget_to_model(budget)
        self._session.add(model)
        try:
            self._session.flush()
        except IntegrityError:
            raise ConflictError(_DUPLICATE_CONFLICT) from None
        return budget_to_entity(model)

    def get_for_owner(self, owner_id: int, budget_id: int) -> Budget | None:
        """Devuelve el Presupuesto si pertenece a ``owner_id`` (D9, DT13)."""
        if not is_valid_db_id(budget_id):
            return None
        stmt = select(BudgetModel).where(
            BudgetModel.id == budget_id,
            BudgetModel.owner_id == owner_id,
        )
        model = self._session.scalars(stmt).first()
        return None if model is None else budget_to_entity(model)

    def list_for_owner(self, owner_id: int) -> list[Budget]:
        """Devuelve los Presupuestos de ``owner_id`` ordenados (Req 29.7).

        Orden por año descendente, mes descendente y luego ``id`` ascendente.
        """
        stmt = (
            select(BudgetModel)
            .where(BudgetModel.owner_id == owner_id)
            .order_by(
                BudgetModel.year.desc(),
                BudgetModel.month.desc(),
                BudgetModel.id.asc(),
            )
        )
        return [budget_to_entity(model) for model in self._session.scalars(stmt)]

    def find_slot(
        self, owner_id: int, category_id: int, period: Period
    ) -> Budget | None:
        """Devuelve el Presupuesto de ese Propietario, Categoría y Período, o ``None``."""
        stmt = select(BudgetModel).where(
            BudgetModel.owner_id == owner_id,
            BudgetModel.category_id == category_id,
            BudgetModel.month == period.month,
            BudgetModel.year == period.year,
        )
        model = self._session.scalars(stmt).first()
        return None if model is None else budget_to_entity(model)

    def update(self, budget: Budget) -> Budget:
        """Persiste los cambios de un Presupuesto con ``flush`` (DT5, Req 13.5, 15.6)."""
        model = self._session.get(BudgetModel, budget.id)
        if model is None:
            raise ConflictError("El presupuesto que se intenta actualizar no existe.")
        budget_to_model(budget, model)
        try:
            self._session.flush()
        except IntegrityError:
            raise ConflictError(_DUPLICATE_CONFLICT) from None
        return budget_to_entity(model)

    def delete(self, budget: Budget) -> None:
        """Elimina el Presupuesto con ``flush`` sin tocar Transacciones (DT5, Req 30.5)."""
        model = self._session.get(BudgetModel, budget.id)
        if model is None:
            return
        self._session.delete(model)
        self._session.flush()
