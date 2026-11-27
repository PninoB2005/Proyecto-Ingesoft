"""Tipos de columna para Money, instantes UTC y fechas (DT1, DT3, Req 12.5)."""

from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import Date, DateTime, Integer
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

from app.domain.value_objects.money import Money


class MoneyCents(TypeDecorator[Money]):
    """Guarda un ``Money`` como entero de centavos (DT1, Req 10.7, 42.6)."""

    impl = Integer
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Dialect) -> int | None:
        if value is None:
            return None
        if not isinstance(value, Money):
            raise TypeError(
                f"MoneyCents espera un Money, no {type(value).__name__}"
            )
        return value.to_cents()

    def process_result_value(self, value: Any, dialect: Dialect) -> Money | None:
        if value is None:
            return None
        return Money.from_cents(int(value))


class UTCDateTime(TypeDecorator[datetime]):
    """Guarda instantes en UTC sin zona y los lee con ``tzinfo=UTC`` (DT3, Req 1.6, 42.7)."""

    impl = DateTime(timezone=False)
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if not isinstance(value, datetime):
            raise TypeError(
                f"UTCDateTime espera un datetime, no {type(value).__name__}"
            )
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("UTCDateTime exige un datetime con zona horaria")
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    def process_result_value(self, value: Any, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=timezone.utc)


class DateOnly(TypeDecorator[date]):
    """Guarda y devuelve un ``date`` puro; rechaza ``datetime`` (Req 12.5)."""

    impl = Date
    cache_ok = True

    def process_bind_param(self, value: Any, dialect: Dialect) -> date | None:
        if value is None:
            return None
        if isinstance(value, datetime) or not isinstance(value, date):
            raise TypeError(
                f"DateOnly espera un date, no {type(value).__name__}"
            )
        return value

    def process_result_value(self, value: Any, dialect: Dialect) -> date | None:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.date()
        return value
