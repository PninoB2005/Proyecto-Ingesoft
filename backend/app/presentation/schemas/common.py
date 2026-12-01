"""Tipos de entrada y salida compartidos por los esquemas (DT10, Req 26.3, 26.9)."""

from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, PlainSerializer

from app.domain.exceptions.errors import DomainError
from app.domain.value_objects.money import Money
from app.domain.value_objects.transaction_date import ensure_supported_date


def _serialize_money(value: Decimal) -> str:
    return f"{Decimal(value).quantize(Decimal('0.01')):f}"


def _validate_positive_money(value: Decimal) -> Decimal:
    try:
        return Money.positive(value).amount
    except DomainError as error:
        raise ValueError(error.message) from None


def _validate_supported_date(value: date) -> date:
    try:
        return ensure_supported_date(value)
    except DomainError as error:
        raise ValueError(error.message) from None


MoneyOut = Annotated[
    Decimal, PlainSerializer(_serialize_money, return_type=str, when_used="always")
]

PositiveMoney = Annotated[Decimal, AfterValidator(_validate_positive_money)]

SupportedDate = Annotated[date, AfterValidator(_validate_supported_date)]
