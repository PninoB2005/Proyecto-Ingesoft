"""Dependencias de Repositorios SQLAlchemy sobre la sesión de la solicitud (Req 40.6)."""

from fastapi import Depends
from sqlalchemy.orm import Session

from app.infrastructure.repositories.sqlalchemy_budget_repository import (
    SqlAlchemyBudgetRepository,
)
from app.infrastructure.repositories.sqlalchemy_category_repository import (
    SqlAlchemyCategoryRepository,
)
from app.infrastructure.repositories.sqlalchemy_transaction_repository import (
    SqlAlchemyTransactionRepository,
)
from app.infrastructure.repositories.sqlalchemy_user_repository import (
    SqlAlchemyUserRepository,
)
from app.presentation.api.dependencies.database import get_session


def get_user_repository(
    session: Session = Depends(get_session),
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(session)


def get_category_repository(
    session: Session = Depends(get_session),
) -> SqlAlchemyCategoryRepository:
    return SqlAlchemyCategoryRepository(session)


def get_transaction_repository(
    session: Session = Depends(get_session),
) -> SqlAlchemyTransactionRepository:
    return SqlAlchemyTransactionRepository(session)


def get_budget_repository(
    session: Session = Depends(get_session),
) -> SqlAlchemyBudgetRepository:
    return SqlAlchemyBudgetRepository(session)
