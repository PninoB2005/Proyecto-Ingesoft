"""Fecha_de_Transacción y Rango_de_Fechas_Soportado (Req 12.1, 12.2).

La Fecha_de_Transacción es una fecha de calendario sin hora ni zona horaria.
El Rango_de_Fechas_Soportado va de ``MIN_DATE`` (2000-01-01) a ``MAX_DATE``
(2100-12-31), ambos inclusive. ``ensure_supported_date`` acepta cualquier
fecha de ese rango, incluidas las posteriores a la Fecha_Actual
(Transacción_Futura, Req 12.2), y rechaza el resto con
``TransactionDateError`` (Req 12.1).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from datetime import date, datetime
from typing import Final

from app.domain.exceptions.errors import TransactionDateError

MIN_DATE: Final = date(2000, 1, 1)
MAX_DATE: Final = date(2100, 12, 31)


def ensure_supported_date(d: date) -> date:
    """Devuelve ``d`` si está dentro del Rango_de_Fechas_Soportado (Req 12.1).

    Lanza ``TransactionDateError`` si ``d`` no es un ``date``, si es un
    ``datetime`` (que lleva hora y no se puede comparar con un ``date``) o si
    queda fuera del intervalo de ``MIN_DATE`` a ``MAX_DATE``. No compara con
    la Fecha_Actual: una fecha futura dentro del rango es válida (Req 12.2).
    """
    if not isinstance(d, date) or isinstance(d, datetime):
        raise TransactionDateError(
            "La fecha de la transacción debe ser una fecha de calendario sin hora."
        )
    if not MIN_DATE <= d <= MAX_DATE:
        raise TransactionDateError(
            "La fecha de la transacción debe estar entre "
            f"{MIN_DATE.isoformat()} y {MAX_DATE.isoformat()}."
        )
    return d
