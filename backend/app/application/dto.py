"""Comandos y resultados de los Casos_de_Uso.

Los DTO son dataclasses congeladas sin dependencia de Pydantic: separan la
entrada y la salida de los Casos_de_Uso de los esquemas HTTP (Req 39.7). La
presentación construye los comandos a partir de los esquemas y convierte los
resultados en esquemas de respuesta.

``TransactionFilters`` no está aquí: vive en
``app.domain.repositories.transaction_repository`` para que el Dominio no
importe la capa de aplicación (Req 39.2).

Este módulo solo importa la biblioteca estándar y ``app.domain`` (Req 39.3).
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.entities.budget import Budget
from app.domain.services.budget_evaluation import BudgetEvaluation
from app.domain.value_objects.enums import MovementType


# --- Autenticación (Req 18, 20) ---


@dataclass(frozen=True)
class RegisterUserCommand:
    """Datos de registro de un Usuario (Req 18)."""

    name: str
    email: str
    password: str


@dataclass(frozen=True)
class LoginCommand:
    """Credenciales de inicio de sesión (Req 20)."""

    email: str
    password: str


@dataclass(frozen=True)
class TokenResult:
    """Token_de_Acceso emitido al iniciar sesión (Req 20.2)."""

    access_token: str
    token_type: str = "bearer"


@dataclass(frozen=True)
class UpdateProfileCommand:
    """Datos que el propio Usuario puede modificar de su cuenta.

    Cada campo es opcional: ``None`` significa "no cambiar". El nombre y el
    Correo_Electrónico se validan en el Dominio; cambiar a un correo ya
    registrado por otro Usuario produce ``ConflictError``.
    """

    name: str | None = None
    email: str | None = None


@dataclass(frozen=True)
class ChangePasswordCommand:
    """Cambio de contraseña del propio Usuario.

    ``current_password`` se verifica contra el Hash_de_Contraseña vigente;
    ``new_password`` debe cumplir la política de longitud.
    """

    current_password: str
    new_password: str


# --- Transacciones, Presupuestos y Categorías (Req 26, 29, 31) ---


@dataclass(frozen=True)
class TransactionCommand:
    """Datos para crear o modificar una Transacción (Req 26, 28).

    ``amount`` llega como ``Decimal`` ya decodificado (DT7); el Dominio lo
    envuelve en ``Money`` y rechaza los valores inválidos (Req 26.4).
    """

    type: MovementType
    amount: Decimal
    category_id: int
    transaction_date: date
    description: str | None


@dataclass(frozen=True)
class BudgetCommand:
    """Datos para crear o modificar un Presupuesto (Req 29, 30).

    ``limit`` llega como ``Decimal`` ya decodificado (DT7, Req 29.4).
    """

    category_id: int
    limit: Decimal
    month: int
    year: int


@dataclass(frozen=True)
class CategoryCommand:
    """Datos para crear o modificar una Categoría (Req 31)."""

    name: str
    type: MovementType
    description: str | None
    is_active: bool = True


@dataclass(frozen=True)
class BudgetView:
    """Presupuesto con su evaluación (Req 29.6, 30.3)."""

    budget: Budget
    evaluation: BudgetEvaluation


# --- Dashboard (Req 32 a 35) ---


@dataclass(frozen=True)
class PeriodQuery:
    """Período consultado, resuelto desde el ``Clock`` cuando falta (D8)."""

    month: int
    year: int


@dataclass(frozen=True)
class SummaryView:
    """Totales de ingresos, gastos y Balance de un Período (Req 32)."""

    month: int
    year: int
    income: Decimal
    expense: Decimal
    balance: Decimal


@dataclass(frozen=True)
class CategoryExpenseView:
    """Gasto total de una Categoría en el Período y su porcentaje (Req 33)."""

    category_id: int
    name: str
    total: Decimal
    percentage: Decimal


@dataclass(frozen=True)
class MonthlySummaryView:
    """Totales de un mes dentro del resumen anual (Req 34)."""

    month: int
    income: Decimal
    expense: Decimal
    balance: Decimal


@dataclass(frozen=True)
class BudgetStatusView:
    """Presupuesto, nombre de su Categoría y evaluación (Req 35.2)."""

    budget: Budget
    category_name: str
    evaluation: BudgetEvaluation


# --- Utilidad_de_Inicialización (Req 44) ---


@dataclass(frozen=True)
class CategorySeed:
    """Categoría_Inicial que la Utilidad_de_Inicialización carga (Req 44.2)."""

    name: str
    type: MovementType
    description: str | None


@dataclass(frozen=True)
class SeedCategoriesResult:
    """Número de Categorías creadas y conservadas en una carga (Req 44.6)."""

    created: int
    kept: int
