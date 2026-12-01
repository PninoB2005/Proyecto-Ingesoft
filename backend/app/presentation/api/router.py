"""Router raíz con prefijo /api/v1 que agrupa los seis routers (Req 37.1)."""

from fastapi import APIRouter

from app.presentation.api.routes import (
    admin,
    auth,
    budgets,
    categories,
    dashboard,
    transactions,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(transactions.router)
api_router.include_router(budgets.router)
api_router.include_router(categories.router)
api_router.include_router(dashboard.router)
api_router.include_router(admin.router)
