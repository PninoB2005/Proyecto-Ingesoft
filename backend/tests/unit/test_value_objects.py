"""Pruebas unitarias de los objetos de valor del Dominio (tarea 2.8).

Verifican con casos concretos y de frontera las reglas de ``Money``
(Req 10.4, 10.5), ``Email`` (Req 2.4), ``CategoryName`` (Req 6.5), ``Period``
(Req 14.4), la Fecha_de_Transacción (Req 12.1) y la política de longitud de
contraseña (Req 18.5).

Cada prueba sigue las secciones Arrange, Act y Assert (Req 45.4), tiene un
nombre que indica la regla y el resultado esperado (Req 45.5) y afirma un
valor concreto o el tipo concreto de la excepción, nunca solo ``DomainError``
(Req 45.6). No usan Base_de_Datos, servidor HTTP ni red (Req 45.3).
"""

from datetime import date
from decimal import Decimal

import pytest

from app.domain.exceptions.errors import (
    CategoryNameError,
    EmailError,
    MoneyError,
    PasswordPolicyError,
    PeriodError,
    TransactionDateError,
)
from app.domain.value_objects.category_name import CategoryName
from app.domain.value_objects.email import Email
from app.domain.value_objects.money import Money
from app.domain.value_objects.password_policy import validate_password_length
from app.domain.value_objects.period import Period
from app.domain.value_objects.transaction_date import ensure_supported_date

# Parte de dominio de los correos de prueba: 12 caracteres con la @.
EMAIL_DOMAIN = "@example.com"


# --- Money: Monto y Límite (Req 10.4, 10.5) ---


def test_money_positive_rejects_zero_amount() -> None:
    """Un Monto igual a cero lanza ``MoneyError`` (Req 10.4)."""
    # Arrange
    zero = Decimal("0.00")

    # Act
    with pytest.raises(MoneyError) as exc_info:
        Money.positive(zero)

    # Assert
    assert exc_info.type is MoneyError


def test_money_positive_rejects_negative_amount() -> None:
    """Un Monto negativo lanza ``MoneyError`` (Req 10.4)."""
    # Arrange
    negative = Decimal("-15.50")

    # Act
    with pytest.raises(MoneyError) as exc_info:
        Money.positive(negative)

    # Assert
    assert exc_info.type is MoneyError


def test_money_from_input_rejects_amount_with_three_decimals() -> None:
    """Un Monto con 3 cifras decimales significativas lanza ``MoneyError`` (Req 10.5)."""
    # Arrange
    three_decimals = Decimal("10.123")

    # Act
    with pytest.raises(MoneyError) as exc_info:
        Money.from_input(three_decimals)

    # Assert
    assert exc_info.type is MoneyError


def test_money_from_input_rejects_amount_above_upper_bound() -> None:
    """Un Monto un centavo mayor que 999999999999.99 lanza ``MoneyError`` (Req 10.5)."""
    # Arrange
    above_bound = Decimal("1000000000000.00")

    # Act
    with pytest.raises(MoneyError) as exc_info:
        Money.from_input(above_bound)

    # Assert
    assert exc_info.type is MoneyError


def test_money_from_input_accepts_decimal_string_with_its_exact_value() -> None:
    """La cadena ``"25.30"`` produce exactamente ``Decimal("25.30")`` (Req 10.5, 10.6)."""
    # Arrange
    decimal_string = "25.30"

    # Act
    money = Money.from_input(decimal_string)

    # Assert
    assert money.amount == Decimal("25.30")
    assert str(money.amount) == "25.30"


# --- Email: Correo_Electrónico (Req 2.4) ---


def test_email_create_rejects_address_without_at_sign() -> None:
    """Un correo sin ``@`` lanza ``EmailError``."""
    # Arrange
    raw = "ana.example.com"

    # Act
    with pytest.raises(EmailError) as exc_info:
        Email.create(raw)

    # Assert
    assert exc_info.type is EmailError


def test_email_create_rejects_address_with_two_at_signs() -> None:
    """Un correo con dos ``@`` lanza ``EmailError``."""
    # Arrange
    raw = "ana@maria@example.com"

    # Act
    with pytest.raises(EmailError) as exc_info:
        Email.create(raw)

    # Assert
    assert exc_info.type is EmailError


def test_email_create_rejects_empty_local_part() -> None:
    """Un correo sin nada antes de ``@`` lanza ``EmailError``."""
    # Arrange
    raw = "@example.com"

    # Act
    with pytest.raises(EmailError) as exc_info:
        Email.create(raw)

    # Assert
    assert exc_info.type is EmailError


def test_email_create_rejects_domain_without_dot() -> None:
    """Un correo cuyo dominio no tiene punto lanza ``EmailError``."""
    # Arrange
    raw = "ana@example"

    # Act
    with pytest.raises(EmailError) as exc_info:
        Email.create(raw)

    # Assert
    assert exc_info.type is EmailError


def test_email_create_rejects_domain_starting_with_dot() -> None:
    """Un correo cuyo dominio empieza con punto lanza ``EmailError``."""
    # Arrange
    raw = "ana@.example.com"

    # Act
    with pytest.raises(EmailError) as exc_info:
        Email.create(raw)

    # Assert
    assert exc_info.type is EmailError


def test_email_create_rejects_domain_ending_with_dot() -> None:
    """Un correo cuyo dominio termina con punto lanza ``EmailError``."""
    # Arrange
    raw = "ana@example.com."

    # Act
    with pytest.raises(EmailError) as exc_info:
        Email.create(raw)

    # Assert
    assert exc_info.type is EmailError


def test_email_create_rejects_address_with_internal_space() -> None:
    """Un correo con un espacio en medio lanza ``EmailError``."""
    # Arrange
    raw = "ana maria@example.com"

    # Act
    with pytest.raises(EmailError) as exc_info:
        Email.create(raw)

    # Assert
    assert exc_info.type is EmailError


def test_email_create_rejects_address_longer_than_254_characters() -> None:
    """Un correo normalizado de 255 caracteres lanza ``EmailError``."""
    # Arrange
    raw = "a" * (255 - len(EMAIL_DOMAIN)) + EMAIL_DOMAIN

    # Act
    with pytest.raises(EmailError) as exc_info:
        Email.create(raw)

    # Assert
    assert exc_info.type is EmailError


def test_email_create_accepts_address_of_exactly_254_characters() -> None:
    """Un correo de 254 caracteres, el máximo permitido, se acepta sin cambios."""
    # Arrange
    raw = "a" * (254 - len(EMAIL_DOMAIN)) + EMAIL_DOMAIN

    # Act
    email = Email.create(raw)

    # Assert
    assert email.value == raw
    assert len(email.value) == 254


# --- CategoryName: nombre de Categoría (Req 6.5) ---


def test_category_name_create_rejects_empty_name() -> None:
    """Un nombre vacío lanza ``CategoryNameError``."""
    # Arrange
    raw = ""

    # Act
    with pytest.raises(CategoryNameError) as exc_info:
        CategoryName.create(raw)

    # Assert
    assert exc_info.type is CategoryNameError


def test_category_name_create_rejects_name_with_only_spaces() -> None:
    """Un nombre que queda vacío al quitar los espacios lanza ``CategoryNameError``."""
    # Arrange
    raw = "   "

    # Act
    with pytest.raises(CategoryNameError) as exc_info:
        CategoryName.create(raw)

    # Assert
    assert exc_info.type is CategoryNameError


def test_category_name_create_rejects_name_of_51_characters() -> None:
    """Un nombre de 51 caracteres lanza ``CategoryNameError``."""
    # Arrange
    raw = "C" * 51

    # Act
    with pytest.raises(CategoryNameError) as exc_info:
        CategoryName.create(raw)

    # Assert
    assert exc_info.type is CategoryNameError


def test_category_name_create_accepts_50_characters_after_stripping_spaces() -> None:
    """Un nombre de 50 caracteres rodeado de espacios se acepta sin los espacios."""
    # Arrange
    letters = "C" * 50
    raw = f"  {letters}  "

    # Act
    name = CategoryName.create(raw)

    # Assert
    assert name.value == letters


# --- Period: mes y año de un Presupuesto (Req 14.4) ---


@pytest.mark.parametrize("month", [0, 13], ids=["month_0", "month_13"])
def test_period_create_rejects_month_outside_1_to_12(month: int) -> None:
    """Un mes 0 o 13 lanza ``PeriodError``."""
    # Arrange
    year = 2026

    # Act
    with pytest.raises(PeriodError) as exc_info:
        Period.create(month, year)

    # Assert
    assert exc_info.type is PeriodError


@pytest.mark.parametrize("year", [1999, 2101], ids=["year_1999", "year_2101"])
def test_period_create_rejects_year_outside_2000_to_2100(year: int) -> None:
    """Un año 1999 o 2101 lanza ``PeriodError``."""
    # Arrange
    month = 6

    # Act
    with pytest.raises(PeriodError) as exc_info:
        Period.create(month, year)

    # Assert
    assert exc_info.type is PeriodError


@pytest.mark.parametrize(
    ("month", "year"), [(1, 2000), (12, 2100)], ids=["2000-01", "2100-12"]
)
def test_period_create_accepts_first_and_last_supported_months(
    month: int, year: int
) -> None:
    """Enero de 2000 y diciembre de 2100 se aceptan con su mes y su año."""
    # Arrange
    expected = (month, year)

    # Act
    period = Period.create(month, year)

    # Assert
    assert (period.month, period.year) == expected


# --- Fecha_de_Transacción: Rango_de_Fechas_Soportado (Req 12.1) ---


@pytest.mark.parametrize("iso_date", ["1999-12-31", "2101-01-01"])
def test_ensure_supported_date_rejects_date_outside_supported_range(
    iso_date: str,
) -> None:
    """Las fechas 1999-12-31 y 2101-01-01 lanzan ``TransactionDateError``."""
    # Arrange
    transaction_date = date.fromisoformat(iso_date)

    # Act
    with pytest.raises(TransactionDateError) as exc_info:
        ensure_supported_date(transaction_date)

    # Assert
    assert exc_info.type is TransactionDateError


@pytest.mark.parametrize("iso_date", ["2000-01-01", "2100-12-31"])
def test_ensure_supported_date_accepts_first_and_last_supported_dates(
    iso_date: str,
) -> None:
    """2000-01-01 y 2100-12-31, los extremos del rango, se aceptan sin cambios."""
    # Arrange
    transaction_date = date.fromisoformat(iso_date)

    # Act
    result = ensure_supported_date(transaction_date)

    # Assert
    assert result == transaction_date


# --- Política de contraseña: de 8 a 128 caracteres (Req 18.5) ---


@pytest.mark.parametrize("length", [7, 129], ids=["7_characters", "129_characters"])
def test_validate_password_length_rejects_length_outside_8_to_128(length: int) -> None:
    """Una contraseña de 7 o de 129 caracteres lanza ``PasswordPolicyError``."""
    # Arrange
    password = "p" * length

    # Act
    with pytest.raises(PasswordPolicyError) as exc_info:
        validate_password_length(password)

    # Assert
    assert exc_info.type is PasswordPolicyError


@pytest.mark.parametrize("length", [8, 128], ids=["8_characters", "128_characters"])
def test_validate_password_length_accepts_8_and_128_characters(length: int) -> None:
    """Una contraseña de 8 o de 128 caracteres cumple la política y no lanza error."""
    # Arrange
    password = "p" * length

    # Act
    result = validate_password_length(password)

    # Assert
    assert result is None
