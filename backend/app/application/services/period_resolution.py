"""Resolución del Período y del año del Dashboard (D8, Req 32.3).

Cada parámetro omitido (``None``) toma el valor correspondiente de la
Fecha_Actual del ``Clock``; los parámetros recibidos se conservan. El
resultado se valida con las reglas de ``Period``: mes de 1 a 12 y año de 2000
a 2100 (Req 14.4, 32.4). Un valor fuera de rango lanza ``PeriodError``; la API
ya responde con 422 antes de llegar aquí, de modo que esta validación es una
defensa en profundidad.

Este módulo solo importa la biblioteca estándar, ``app.domain`` y
``app.application`` (Req 39.3).
"""

from app.application.dto import PeriodQuery
from app.application.ports import Clock
from app.domain.value_objects.period import Period


def resolve_period(clock: Clock, month: int | None, year: int | None) -> PeriodQuery:
    """Devuelve el ``PeriodQuery`` con ``month`` y ``year`` o los de la Fecha_Actual.

    Llama a ``clock.today()`` solo si falta algún valor, y como mucho una vez,
    para que mes y año salgan de la misma fecha. Lanza ``PeriodError`` si el
    mes no es un entero de 1 a 12 o el año no es un entero de 2000 a 2100.
    """
    if month is None or year is None:
        today = clock.today()
        if month is None:
            month = today.month
        if year is None:
            year = today.year
    period = Period.create(month, year)
    return PeriodQuery(month=period.month, year=period.year)


def resolve_year(clock: Clock, year: int | None) -> int:
    """Devuelve ``year`` o el año de la Fecha_Actual si se omite (Req 34.1, D8).

    Lanza ``PeriodError`` si el año no es un entero de 2000 a 2100.
    """
    if year is None:
        year = clock.today().year
    return Period.create(1, year).year
