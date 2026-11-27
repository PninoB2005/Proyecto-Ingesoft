"""Servicio de dominio del Balance (Req 17, DT2).

El Balance de un conjunto de Transacciones es la suma de los Montos de tipo
``INGRESO`` menos la suma de los Montos de tipo ``GASTO`` (Glosario). Las
sumas empiezan en ``Decimal("0.00")`` y usan solo aritmética ``Decimal``,
nunca ``float`` (Req 10.3, 17.1). Cada resultado tiene exactamente 2 cifras
decimales. La suma no depende del orden de las Transacciones (Req 17.5) y
puede ser negativa (Req 17.3).

Las Transacciones llegan ya filtradas por Propietario desde el Repositorio
(Req 17.6); este módulo no consulta la Base_de_Datos (DT2).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from collections.abc import Iterable
from decimal import ROUND_HALF_UP, Decimal, localcontext

from app.domain.entities.transaction import Transaction
from app.domain.value_objects.enums import MovementType

_CENT = Decimal("0.01")
_ZERO = Decimal("0.00")
# Precisión holgada para que ninguna suma de Montos se redondee.
_PRECISION = 50


def compute_totals(
    transactions: Iterable[Transaction],
) -> tuple[Decimal, Decimal, Decimal]:
    """Devuelve ``(total_ingresos, total_gastos, balance)`` (Req 17.1 a 17.3).

    Recorre ``transactions`` una sola vez, así que acepta cualquier iterable.
    Un conjunto vacío da ``(0.00, 0.00, 0.00)`` (Req 17.2). Los tres valores
    son ``Decimal`` con exactamente 2 cifras decimales; el Balance puede ser
    negativo. Lanza ``TypeError`` si un elemento no es una ``Transaction``.
    """
    total_income = _ZERO
    total_expense = _ZERO
    with localcontext() as ctx:
        ctx.prec = _PRECISION
        for transaction in transactions:
            if not isinstance(transaction, Transaction):
                raise TypeError(
                    "El balance solo se calcula sobre transacciones."
                )
            if transaction.type == MovementType.INGRESO:
                total_income += transaction.amount.amount
            elif transaction.type == MovementType.GASTO:
                total_expense += transaction.amount.amount
        balance = total_income - total_expense
        return (
            total_income.quantize(_CENT, rounding=ROUND_HALF_UP),
            total_expense.quantize(_CENT, rounding=ROUND_HALF_UP),
            balance.quantize(_CENT, rounding=ROUND_HALF_UP),
        )


def compute_balance(transactions: Iterable[Transaction]) -> Decimal:
    """Devuelve el Balance de ``transactions`` con 2 cifras decimales (Req 17.1).

    Es la suma de los Montos ``INGRESO`` menos la suma de los Montos
    ``GASTO``. Un conjunto vacío da ``Decimal("0.00")`` (Req 17.2).
    """
    return compute_totals(transactions)[2]
