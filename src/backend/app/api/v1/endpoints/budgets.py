from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user_id
from app.db.session import get_db
from app.schemas.budget import (
    BudgetDefineRequest,
    BudgetRead,
    BudgetSummaryRead,
    BudgetUpdateRequest,
    CategoryBudgetRead,
)

router = APIRouter(prefix="/budgets", tags=["Budgets"])


@router.post("", response_model=BudgetRead, status_code=status.HTTP_201_CREATED)
def create_budget(
    payload: BudgetDefineRequest,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    # STUB TEMPORAL: Reemplazar con BudgetService(db).define_monthly_budget(...)
    now = datetime.now(timezone.utc)
    allocations_read = [
        CategoryBudgetRead(
            id=uuid4(),
            category_id=item.category_id,
            category_name="Categoría Asignada",
            category_type="Need",
            allocated_amount=item.allocated_amount,
        )
        for item in payload.allocations
    ]
    total = sum((item.allocated_amount for item in payload.allocations), Decimal("0.00"))

    return BudgetRead(
        id=uuid4(),
        month=payload.month,
        year=payload.year,
        currency="COP",
        total_budgeted=total,
        created_at=now,
        allocations=allocations_read,
    )


@router.get("", response_model=list[BudgetSummaryRead], status_code=status.HTTP_200_OK)
def list_budgets(
    year: int | None = Query(default=None, ge=2000, le=2100),
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    # STUB TEMPORAL: Reemplazar con BudgetService(db).list_budgets(...)
    return []


@router.get("/period", response_model=BudgetRead, status_code=status.HTTP_200_OK)
def get_budget_by_period(
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000, le=2100),
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    # STUB TEMPORAL: Reemplazar con BudgetService(db).get_budget_by_period(...)
    if month != 12 or year != 2026:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found for this period",
        )
    now = datetime.now(timezone.utc)
    return BudgetRead(
        id=UUID("66666666-6666-6666-6666-666666666666"),
        month=month,
        year=year,
        currency="COP",
        total_budgeted=Decimal("1000000.00"),
        created_at=now,
        allocations=[],
    )


@router.get("/{budget_id}", response_model=BudgetRead, status_code=status.HTTP_200_OK)
def get_budget(
    budget_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    # STUB TEMPORAL: Reemplazar con BudgetService(db).get_budget(...)
    now = datetime.now(timezone.utc)
    return BudgetRead(
        id=budget_id,
        month=12,
        year=2026,
        currency="COP",
        total_budgeted=Decimal("1000000.00"),
        created_at=now,
        allocations=[],
    )


@router.patch("/{budget_id}", response_model=BudgetRead, status_code=status.HTTP_200_OK)
def update_budget(
    budget_id: UUID,
    payload: BudgetUpdateRequest,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    # STUB TEMPORAL: Reemplazar con BudgetService(db).ModifyBudget(...)
    now = datetime.now(timezone.utc)
    allocations_read = [
        CategoryBudgetRead(
            id=uuid4(),
            category_id=item.category_id,
            category_name="Categoría Actualizada",
            category_type="Need",
            allocated_amount=item.allocated_amount,
        )
        for item in payload.allocations
    ]
    total = sum((item.allocated_amount for item in payload.allocations), Decimal("0.00"))

    return BudgetRead(
        id=budget_id,
        month=12,
        year=2026,
        currency="COP",
        total_budgeted=total,
        created_at=now,
        allocations=allocations_read,
    )


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    # STUB TEMPORAL: Reemplazar con BudgetService(db).RemoveBudget(...)
    return Response(status_code=status.HTTP_204_NO_CONTENT)