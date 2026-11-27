"""Servicio de dominio de evaluación del Presupuesto (Req 16, DT2).

``accumulate_spent`` calcula el Gasto_Acumulado de un Presupuesto: la suma de
los Montos de las Transacciones ``GASTO`` del Propietario del Presupuesto, en
su Categoría y con Fecha_de_Transacción dentro de su Período, incluidas las
Transacciones_Futuras de ese Período (Glosario, Req 16.1, D1).

``evaluate_budget`` calcula el Porcentaje_Consumido como
``spent * 100 / limit`` con precisión de 50 dígitos, redondeado a 2 cifras
decimales con ``ROUND_HALF_UP`` (Req 16.4), y asigna exactamente un estado
(Req 16.9) con comparaciones ``Decimal`` exactas, sin usar el porcentaje
redondeado (Req 16.8):

- ``spent * 100 < limit * 80``: ``OK`` (Req 16.5).
- si no, ``spent <= limit``: ``WARNING``, Advertencia_de_Presupuesto (Req 16.6).
- si no: ``EXCEEDED``, Alerta_de_Exceso (Req 16.7).

Ninguna función modifica el Presupuesto, el Límite ni las Transacciones
(Req 16.11). Solo se usa aritmética ``Decimal``, nunca ``float`` (Req 10.3).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, localcontext

from app.domain.entities.budget import Budget
from app.domain.entities.transaction import Transaction
from app.domain.exceptions.errors import MoneyError
from app.domain.value_objects.enums import BudgetStatus, MovementType
from app.domain.value_objects.money import Money

_CENT = Decimal("0.01")
_ZERO = Decimal("0.00")
_HUNDRED = Decimal(100)
_WARNING_PERCENT = Decimal(80)
# Precisión holgada (Req 16.4): los productos y las sumas de Montos de hasta
# 14 dígitos son exactos y la división tiene dígitos de sobra para redondear.
_PRECISION = 50


@dataclass(frozen=True)
class BudgetEvaluation:
    """Resultado de evaluar un Presupuesto (Req 16.2 a 16.9).

    ``spent`` es el Gasto_Acumulado y ``percentage`` el Porcentaje_Consumido,
    ambos ``Decimal`` con 2 cifras decimales; ``status`` es el estado.
    """

    spent: Decimal
    percentage: Decimal
    status: BudgetStatus


def accumulate_spent(budget: Budget, transactions: Iterable[Transaction]) -> Decimal:
    """Devuelve el Gasto_Acumulado de ``budget`` con 2 cifras decimales (Req 16.1).

    Suma con ``Decimal``, desde ``Decimal("0.00")``, los Montos de las
    Transacciones de ``transactions`` que cumplen a la vez: tipo ``GASTO``,
    ``owner_id`` y ``category_id`` iguales a los del Presupuesto y
    Fecha_de_Transacción dentro de su Período. Las demás se ignoran. Sin
    Transacciones que cumplan, devuelve ``0.00`` (Req 16.2). Agregar una
    Transacción que cumple incrementa el resultado exactamente en su Monto
    (Req 16.3). Recorre ``transactions`` una sola vez.

    Lanza ``TypeError`` si ``budget`` no es un ``Budget`` o si un elemento de
    ``transactions`` no es una ``Transaction``.
    """
    if not isinstance(budget, Budget):
        raise TypeError("El gasto acumulado solo se calcula para un presupuesto.")
    total = _ZERO
    with localcontext() as ctx:
        ctx.prec = _PRECISION
        for transaction in transactions:
            if not isinstance(transaction, Transaction):
                raise TypeError(
                    "El gasto acumulado solo se calcula sobre transacciones."
                )
            if (
                transaction.type == MovementType.GASTO
                and transaction.owner_id == budget.owner_id
                and transaction.category_id == budget.category_id
                and budget.period.contains(transaction.transaction_date)
            ):
                total += transaction.amount.amount
        return total.quantize(_CENT, rounding=ROUND_HALF_UP)


def _check_limit(limit: object) -> Decimal:
    """Exige un Límite ``Money`` mayor que cero y devuelve su ``Decimal`` (Req 14.2)."""
    if not isinstance(limit, Money):
        raise MoneyError("El límite del presupuesto debe ser un Money.")
    if limit.amount <= _ZERO:
        raise MoneyError("El límite del presupuesto debe ser mayor que cero.")
    return limit.amount


def _check_spent(spent: object) -> Decimal:
    """Exige un Gasto_Acumulado ``Decimal`` finito, >= 0 y con hasta 2 decimales.

    Devuelve el valor con exactamente 2 cifras decimales; ``-0.00`` se
    normaliza a ``0.00``. Lanza ``MoneyError`` en otro caso.
    """
    if not isinstance(spent, Decimal):
        raise MoneyError("El gasto acumulado debe ser un número Decimal.")
    if not spent.is_finite():
        raise MoneyError("El gasto acumulado debe ser un número finito.")
    if spent < _ZERO:
        raise MoneyError("El gasto acumulado no puede ser negativo.")
    with localcontext() as ctx:
        ctx.prec = _PRECISION
        quantized = spent.quantize(_CENT, rounding=ROUND_HALF_UP)
    if quantized != spent:
        raise MoneyError(
            "El gasto acumulado no puede tener más de 2 cifras decimales."
        )
    return _ZERO if quantized == _ZERO else quantized


def evaluate_budget(limit: Money, spent: Decimal) -> BudgetEvaluation:
    """Evalúa un Presupuesto con Límite ``limit`` y Gasto_Acumulado ``spent``.

    Devuelve un ``BudgetEvaluation`` con ``spent`` a 2 decimales, el
    Porcentaje_Consumido ``spent * 100 / limit`` calculado con ``prec`` 50 y
    cuantizado a ``0.01`` con ``ROUND_HALF_UP`` (Req 16.4) y el estado según
    las comparaciones exactas del encabezado del módulo (Req 16.5 a 16.9).
    Sin gastos devuelve ``0.00`` y ``0.00`` con estado ``OK`` (Req 16.2).

    Lanza ``MoneyError`` si ``limit`` no es un ``Money`` mayor que cero o si
    ``spent`` no es un ``Decimal`` finito, mayor o igual que cero y con hasta
    2 cifras decimales. No modifica sus argumentos (Req 16.11).
    """
    limit_amount = _check_limit(limit)
    spent_amount = _check_spent(spent)
    with localcontext() as ctx:
        ctx.prec = _PRECISION
        percentage = (spent_amount * _HUNDRED / limit_amount).quantize(
            _CENT, rounding=ROUND_HALF_UP
        )
        if spent_amount * _HUNDRED < limit_amount * _WARNING_PERCENT:
            status = BudgetStatus.OK
        elif spent_amount <= limit_amount:
            status = BudgetStatus.WARNING
        else:
            status = BudgetStatus.EXCEEDED
    return BudgetEvaluation(spent=spent_amount, percentage=percentage, status=status)
