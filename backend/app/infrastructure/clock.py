"""Reloj del sistema en UTC, adaptador del puerto ``Clock`` (D8, DT4)."""

from datetime import date, datetime, timezone


class SystemClock:
    """Entrega el instante actual y la Fecha_Actual en UTC."""

    def now(self) -> datetime:
        """Instante actual con ``tzinfo=UTC``."""
        return datetime.now(timezone.utc)

    def today(self) -> date:
        """Fecha_Actual en UTC (Req 32.3, D8)."""
        return self.now().date()
