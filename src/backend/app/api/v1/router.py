from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    balances,
    budgets,
    categories,
    expenses,
    incomes,
    paymethods,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(categories.router)
api_router.include_router(paymethods.router)
api_router.include_router(budgets.router)
api_router.include_router(expenses.router)
api_router.include_router(incomes.router)
api_router.include_router(balances.router)