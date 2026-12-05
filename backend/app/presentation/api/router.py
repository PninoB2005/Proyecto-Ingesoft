
"""Router raíz con prefijo /api/v1 que agrupa los routers de la API."""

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

# Endpoint de salud: no requiere autenticación.
@api_router.get("/salud", tags=["salud"])
def health_check():
    return {"status": "ok"}


api_router.include_router(auth.router)
api_router.include_router(transactions.router)
api_router.include_router(budgets.router)
api_router.include_router(categories.router)
api_router.include_router(dashboard.router)
api_router.include_router(admin.router)
