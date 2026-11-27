"""Objeto de valor Money: Monto y Límite (Req 10.3 a 10.7, 14.2, 14.3).

Toda la aritmética y toda comparación usan ``Decimal``, nunca ``float``
(Req 10.3). Un ``Money`` guarda siempre un ``Decimal`` finito con exactamente
2 cifras decimales (Req 10.6). ``to_cents`` y ``from_cents`` convierten el
valor en un entero de centavos y de vuelta sin pérdida, para persistirlo
(Req 10.7, DT1).

Este módulo solo usa la biblioteca estándar y ``app.domain`` (Req 39.2).
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import ClassVar

from app.domain.exceptions.errors import MoneyError

_CENT = Decimal("0.01")
_ZERO = Decimal("0")
_NOT_A_NUMBER = "El monto debe ser un número decimal válido."


def _to_decimal(value: object) -> Decimal:
    """Convierte un ``Decimal``, un ``int`` o un ``str`` en ``Decimal``.

    Rechaza con ``MoneyError`` los ``bool``, los ``float``, cualquier otro
    tipo y los textos que no son un número decimal.
    """
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return Decimal(value)
    if isinstance(value, str):
        try:
            return Decimal(value)
        except InvalidOperation:
            raise MoneyError(_NOT_A_NUMBER) from None
    raise MoneyError(_NOT_A_NUMBER)


@dataclass(frozen=True, order=True)
class Money:
    """Cantidad monetaria con exactamente 2 cifras decimales.

    Se crea con ``from_input`` o ``positive`` a partir de datos de entrada y
    con ``from_cents`` al leer de la Base_de_Datos. ``==``, ``<``, ``<=``,
    ``>`` y ``>=`` comparan el ``Decimal`` exacto, sin redondear (Req 16.8), y
    solo entre ``Money``. ``+`` y ``-`` devuelven un ``Money`` nuevo.
    """

    amount: Decimal
    MAX: ClassVar[Decimal] = Decimal("999999999999.99")

    def __post_init__(self) -> None:
        # Invariante del objeto de valor: un Decimal con exponente -2. NaN e
        # Infinity tienen un exponente no entero y también se rechazan.
        if (
            not isinstance(self.amount, Decimal)
            or self.amount.as_tuple().exponent != -2
        ):
            raise MoneyError(
                "El monto debe ser un Decimal con exactamente 2 cifras decimales."
            )

    @classmethod
    def from_input(cls, value: Decimal | int | str) -> "Money":
        """Valida y normaliza un Monto o Límite recibido (Req 10.5, 10.6, 14.3).

        Lanza ``MoneyError`` si el valor no es finito, si su magnitud supera
        ``MAX`` o si tiene más de 2 cifras decimales significativas (``10.500``
        se acepta como ``10.50``). La cota se comprueba antes de cuantizar,
        porque ``quantize`` lanza ``InvalidOperation`` cuando el resultado
        supera la precisión del contexto. El valor aceptado se cuantiza a 2
        decimales con ``ROUND_HALF_UP`` y conserva su valor numérico.
        Acepta cero y negativos; ``positive`` exige además un valor > 0.
        """
        number = _to_decimal(value)
        if not number.is_finite():
            raise MoneyError("El monto debe ser un número finito.")
        if number.copy_abs() > cls.MAX:
            raise MoneyError(f"El monto no puede superar {cls.MAX} en valor absoluto.")
        quantized = number.quantize(_CENT, rounding=ROUND_HALF_UP)
        if quantized != number:
            raise MoneyError("El monto no puede tener más de 2 cifras decimales.")
        return cls(quantized)

    @classmethod
    def positive(cls, value: Decimal | int | str) -> "Money":
        """Aplica ``from_input`` y exige un valor mayor que cero (Req 10.4, 14.2)."""
        money = cls.from_input(value)
        if money.amount <= _ZERO:
            raise MoneyError("El monto debe ser mayor que cero.")
        return money

    @classmethod
    def from_cents(cls, cents: int) -> "Money":
        """Crea un ``Money`` desde un entero de centavos leído de la Base_de_Datos (DT1)."""
        if isinstance(cents, bool) or not isinstance(cents, int):
            raise MoneyError("El monto en centavos debe ser un número entero.")
        return cls(Decimal(cents).scaleb(-2))

    def to_cents(self) -> int:
        """Devuelve el valor como entero de centavos para la Base_de_Datos (DT1)."""
        return int(self.amount.scaleb(2))

    def __add__(self, other: "Money") -> "Money":
        """Suma exacta en ``Decimal``."""
        if not isinstance(other, Money):
            return NotImplemented
        return Money(self.amount + other.amount)

    def __sub__(self, other: "Money") -> "Money":
        """Resta exacta en ``Decimal``; el resultado puede ser negativo (Balance)."""
        if not isinstance(other, Money):
            return NotImplemented
        return Money(self.amount - other.amount)
