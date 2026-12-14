from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.deps import get_budget_service
from app.core.security import get_current_user_id
from app.repositories.exceptions import (
    ConstraintViolationError,
    DuplicateError,
    ReferenceNotFoundError,
    StorageError,
)
from app.schemas.budget import (
    BudgetDefineRequest,
    BudgetRead,
    BudgetSummaryRead,
    BudgetUpdateRequest,
    CategoryBudgetRead,
)
from app.services.budgets import BudgetService

router = APIRouter(prefix="/budgets", tags=["Budgets"])


def _to_budget_read(budget) -> BudgetRead:
    allocations = [
        CategoryBudgetRead(
            id=cb.id,
            category_id=cb.category_id,
            category_name=cb.category.name,
            category_type=cb.category.type.value,
            allocated_amount=cb.allocated_amount,
        )
        for cb in budget.category_budgets
    ]
    return BudgetRead(
        id=budget.id,
        month=budget.month,
        year=budget.year,
        currency=budget.currency,
        total_budgeted=budget.get_total_budgeted(),
        created_at=budget.created_at,
        allocations=allocations,
    )


@router.post("", response_model=BudgetRead, status_code=status.HTTP_201_CREATED)
def create_budget(
    payload: BudgetDefineRequest,
    current_user_id: UUID = Depends(get_current_user_id),
    service: BudgetService = Depends(get_budget_service),
):
    try:
        budget = service.define_monthly_budget(
            current_user_id,
            payload.month,
            payload.year,
            payload.allocations,
        )
    except DuplicateError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Budget already exists for this period",
        )
    except (ValueError, ConstraintViolationError, ReferenceNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    return _to_budget_read(budget)


@router.get("", response_model=list[BudgetSummaryRead], status_code=status.HTTP_200_OK)
def list_budgets(
    year: int | None = Query(default=None, ge=2000, le=2100),
    current_user_id: UUID = Depends(get_current_user_id),
    service: BudgetService = Depends(get_budget_service),
):
    try:
        budgets = service.list_budgets(current_user_id, year=year)
        return [
            BudgetSummaryRead(
                id=b.id,
                month=b.month,
                year=b.year,
                currency=b.currency,
                total_budgeted=service.get_budget_total(b.id),
                created_at=b.created_at,
            )
            for b in budgets
        ]
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )


@router.get("/period", response_model=BudgetRead, status_code=status.HTTP_200_OK)
def get_budget_by_period(
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2000, le=2100),
    current_user_id: UUID = Depends(get_current_user_id),
    service: BudgetService = Depends(get_budget_service),
):
    try:
        budget = service.get_budget_by_period(current_user_id, month, year)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if budget is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found for this period",
        )
    return _to_budget_read(budget)


@router.get("/{budget_id}", response_model=BudgetRead, status_code=status.HTTP_200_OK)
def get_budget(
    budget_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    service: BudgetService = Depends(get_budget_service),
):
    try:
        budget = service.get_budget(budget_id, current_user_id)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if budget is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found",
        )
    return _to_budget_read(budget)


@router.patch("/{budget_id}", response_model=BudgetRead, status_code=status.HTTP_200_OK)
def update_budget(
    budget_id: UUID,
    payload: BudgetUpdateRequest,
    current_user_id: UUID = Depends(get_current_user_id),
    service: BudgetService = Depends(get_budget_service),
):
    try:
        budget = service.update_budget(budget_id, current_user_id, payload.allocations)
    except (ValueError, ConstraintViolationError, ReferenceNotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if budget is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found",
        )
    return _to_budget_read(budget)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    service: BudgetService = Depends(get_budget_service),
):
    try:
        deleted = service.delete_budget(budget_id, current_user_id)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Budget not found",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
