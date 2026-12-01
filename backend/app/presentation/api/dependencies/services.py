"""Dependencias de servicios y Unit of Work desde ``app.state`` (DT9, DT12)."""

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.application.ports import Clock, PasswordHasher, TokenService, UnitOfWork
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.presentation.api.dependencies.database import get_session

_DUMMY_PASSWORD = "dummy-password-para-login"


def get_clock(request: Request) -> Clock:
    return request.app.state.clock


def get_password_hasher(request: Request) -> PasswordHasher:
    return request.app.state.password_hasher


def get_token_service(request: Request) -> TokenService:
    return request.app.state.token_service


def get_unit_of_work(session: Session = Depends(get_session)) -> UnitOfWork:
    return SqlAlchemyUnitOfWork(session)


def get_dummy_password_hash(
    request: Request, hasher: PasswordHasher = Depends(get_password_hasher)
) -> str:
    cached = getattr(request.app.state, "dummy_password_hash", None)
    if cached is None:
        cached = hasher.hash(_DUMMY_PASSWORD)
        request.app.state.dummy_password_hash = cached
    return cached
