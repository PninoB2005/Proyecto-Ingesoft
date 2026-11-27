"""Objeto de valor Period: Período (Req 12.3, 14.4).

Un Período es un mes de calendario: un mes de 1 a 12 y un año de 2000 a 2100,
los años del Rango_de_Fechas_Soportado (Req 14.4). El Período de una
Transacción depende solo del mes y el año de su Fecha_de_Transacción, no del
día ni de la Fecha_Actual (Req 12.3): ``Period.from_date`` lo calcula y
``contains`` indica si una fecha pertenece al Período. ``first_day`` y
``last_day`` devuelven el primer y el último día del mes.

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

import calendar
from dataclasses import dataclass
from datetime import date, datetime
from typing import ClassVar

from app.domain.exceptions.errors import PeriodError
from app.domain.value_objects.transaction_date import MAX_DATE, MIN_DATE


def _is_int(value: object) -> bool:
    """Indica si ``value`` es un ``int`` y no un ``bool``."""
    return isinstance(value, int) and not isinstance(value, bool)


def _require_calendar_date(d: object) -> date:
    """Devuelve ``d`` si es un ``date`` sin hora; si no, lanza ``PeriodError``."""
    if not isinstance(d, date) or isinstance(d, datetime):
        raise PeriodError("La fecha debe ser una fecha de calendario sin hora.")
    return d


@dataclass(frozen=True)
class Period:
    """Mes de calendario identificado por ``month`` y ``year``.

    Se crea con ``create`` desde un mes y un año recibidos o con ``from_date``
    desde una fecha. La construcción directa aplica las mismas reglas, de modo
    que no existe un ``Period`` fuera de rango.
    """

    month: int
    year: int
    MIN_YEAR: ClassVar[int] = MIN_DATE.year
    MAX_YEAR: ClassVar[int] = MAX_DATE.year

    def __post_init__(self) -> None:
        if not _is_int(self.month) or not 1 <= self.month <= 12:
            raise PeriodError(
                "El mes del período debe ser un número entero entre 1 y 12."
            )
        if not _is_int(self.year) or not self.MIN_YEAR <= self.year <= self.MAX_YEAR:
            raise PeriodError(
                "El año del período debe ser un número entero entre "
                f"{self.MIN_YEAR} y {self.MAX_YEAR}."
            )

    @classmethod
    def create(cls, month: int, year: int) -> "Period":
        """Valida y crea un Período (Req 14.4).

        Lanza ``PeriodError`` si ``month`` no es un entero de 1 a 12 o si
        ``year`` no es un entero de 2000 a 2100. Un ``bool`` no cuenta como
        entero.
        """
        return cls(month=month, year=year)

    @classmethod
    def from_date(cls, d: date) -> "Period":
        """Devuelve el Período con el mes y el año de ``d`` (Req 12.3).

        El día de ``d`` no influye. Lanza ``PeriodError`` si ``d`` no es un
        ``date`` sin hora o si su año queda fuera de 2000 a 2100.
        """
        d = _require_calendar_date(d)
        return cls(month=d.month, year=d.year)

    def contains(self, d: date) -> bool:
        """Indica si ``d`` tiene el mes y el año de este Período.

        Lanza ``PeriodError`` si ``d`` no es un ``date`` sin hora.
        """
        d = _require_calendar_date(d)
        return d.month == self.month and d.year == self.year

    def first_day(self) -> date:
        """Devuelve el primer día del mes del Período."""
        return date(self.year, self.month, 1)

    def last_day(self) -> date:
        """Devuelve el último día del mes del Período, años bisiestos incluidos."""
        _, days_in_month = calendar.monthrange(self.year, self.month)
        return date(self.year, self.month, days_in_month)
