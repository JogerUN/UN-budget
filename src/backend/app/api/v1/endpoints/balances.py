from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user_id
from app.db.session import get_db
from app.schemas.balance import CategoryBalanceItem, MonthlyBalanceResponse

router = APIRouter(prefix="/balances", tags=["Balances"])


@router.get("/monthly", response_model=MonthlyBalanceResponse, status_code=status.HTTP_200_OK)
def get_monthly_balance(
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000, le=2100),
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    # STUB TEMPORAL: Reemplazar con BalanceManager(db).get_monthly_balance(current_user_id, month, year)
    return MonthlyBalanceResponse(
        month=month,
        year=year,
        currency="COP",
        total_budgeted_cop=Decimal("1000000.00"),
        total_spent_cop=Decimal("45000.00"),
        total_received_income_cop=Decimal("2500000.00"),
        total_scheduled_income_cop=Decimal("500000.00"),
        net_balance_cop=Decimal("2455000.00"),
        categories=[
            CategoryBalanceItem(
                category_id=UUID("22222222-2222-2222-2222-222222222222"),
                category_name="Alimentación",
                category_type="Need",
                allocated_cop=Decimal("600000.00"),
                spent_cop=Decimal("45000.00"),
                remaining_cop=Decimal("555000.00"),
                is_overrun=False,
            )
        ],
    )