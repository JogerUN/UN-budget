from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import get_balance_manager
from app.core.security import get_current_user_id
from app.repositories.exceptions import StorageError
from app.schemas.balance import MonthlyBalanceResponse
from app.services.balances import BalanceManager

router = APIRouter(prefix="/balances", tags=["Balances"])


@router.get("/monthly", response_model=MonthlyBalanceResponse, status_code=status.HTTP_200_OK)
def get_monthly_balance(
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000, le=2100),
    current_user_id: UUID = Depends(get_current_user_id),
    balance_manager: BalanceManager = Depends(get_balance_manager),
):
    try:
        return balance_manager.get_monthly_balance(current_user_id, month, year)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
