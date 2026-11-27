"""Excepciones del Dominio de Budgetly.

Cada excepción de dominio representa un Error_de_Regla_de_Negocio: el
manejador de errores la traduce a HTTP 400 con el ``code``
``BUSINESS_RULE_VIOLATION`` (D7, Req 37.2, 37.10). Las subclases existen para
dar un ``message`` claro en español (Req 38.5) y para que las pruebas afirmen
el tipo concreto de la excepción (Req 45.6).

Este módulo solo usa la biblioteca estándar (Req 39.2).
"""


class DomainError(Exception):
    """Incumple una regla del Dominio.

    El Caso_de_Uso la propaga y el manejador la traduce a 400
    ``BUSINESS_RULE_VIOLATION`` (Req 37.2, 37.10). ``message`` se escribe en
    español (Req 38.5). Si se omite, se usa el ``default_message`` de la clase.
    """

    default_message = "La operación incumple una regla de negocio."

    def __init__(self, message: str | None = None) -> None:
        self.message = self.default_message if message is None else message
        super().__init__(self.message)


class MoneyError(DomainError):
    """Monto o Límite inválido (Req 10.4, 10.5, 14.2)."""

    default_message = "El monto no es válido."


class EmailError(DomainError):
    """Correo_Electrónico inválido (Req 2.4)."""

    default_message = "El correo electrónico no es válido."


class UserNameError(DomainError):
    """Nombre de Usuario inválido (Req 2.1, 2.2).

    La Utilidad_de_Inicialización la distingue para nombrar la variable
    ``INITIAL_ADMIN_NAME`` en su mensaje de error (Req 25.4).
    """

    default_message = "El nombre del usuario no es válido."


class CategoryNameError(DomainError):
    """Nombre de Categoría inválido (Req 6.5)."""

    default_message = "El nombre de la categoría no es válido."


class PeriodError(DomainError):
    """Período con mes o año fuera de rango (Req 14.4)."""

    default_message = "El período no es válido."


class TransactionDateError(DomainError):
    """Fecha_de_Transacción fuera del Rango_de_Fechas_Soportado (Req 12.1)."""

    default_message = "La fecha de la transacción no es válida."


class MovementTypeError(DomainError):
    """Tipo_de_Movimiento distinto de INGRESO y de GASTO (Req 6.2, 10.2)."""

    default_message = "El tipo de movimiento no es válido."


class PasswordPolicyError(DomainError):
    """Contraseña que incumple la política de longitud (Req 18.5, 25.3)."""

    default_message = "La contraseña no cumple la política de contraseñas."


class OwnershipError(DomainError):
    """Identificador del Propietario ausente o no positivo (Req 13.1)."""

    default_message = "El propietario del recurso no es válido."


class CategoryTypeMismatchError(DomainError):
    """Tipo_de_Movimiento incompatible con la Categoría (Req 11.2, 14.6)."""

    default_message = "El tipo de movimiento no coincide con el de la categoría."


class InactiveCategoryError(DomainError):
    """Asignación de una Categoría que no es Categoría_Activa (Req 11.3, 11.4, 14.7)."""

    default_message = "La categoría no está activa."
