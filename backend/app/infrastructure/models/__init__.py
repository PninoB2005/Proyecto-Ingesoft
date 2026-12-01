"""Modelos ORM de Budgetly.

Excepción a la regla de ``__init__.py`` vacíos: este paquete importa los
cuatro modelos para que ``Base.metadata`` quede completo al importar el
paquete, de modo que Alembic y las pruebas vean todas las tablas.
"""

from app.infrastructure.models.budget import BudgetModel
from app.infrastructure.models.category import CategoryModel
from app.infrastructure.models.transaction import TransactionModel
from app.infrastructure.models.user import UserModel

__all__ = [
    "BudgetModel",
    "CategoryModel",
    "TransactionModel",
    "UserModel",
]
