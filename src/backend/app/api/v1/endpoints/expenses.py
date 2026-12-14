from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.deps import (
    get_modify_expense,
    get_query_expenses,
    get_register_expense,
    get_remove_expense,
)
from app.core.security import get_current_user_id
from app.repositories.contracts import ExpenseFilters
from app.repositories.exceptions import StorageError
from app.schemas.expense import (
    ExpenseCreate,
    ExpenseListResponse,
    ExpenseRead,
    ExpenseRegistrationResponse,
    ExpenseUpdate,
)
from app.services.expenses import (
    ModifyExpense,
    QueryExpenses,
    RegisterExpense,
    RemoveExpense,
)

router = APIRouter(prefix="/expenses", tags=["Expenses"])


@router.post(
    "",
    response_model=ExpenseRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_expense(
    payload: ExpenseCreate,
    current_user_id: UUID = Depends(get_current_user_id),
    service: RegisterExpense = Depends(get_register_expense),
):
    try:
        result = service.register_expense(payload, current_user_id)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )

    if result.status == "Rejected":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.error or "InvalidData",
        )
    if result.status == "Failed":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=result.error or "StorageError",
        )

    return ExpenseRegistrationResponse(
        status=result.status,
        error=result.error,
        alert=result.alert,
        expense=ExpenseRead.model_validate(result.entity) if result.entity is not None else None,
    )


@router.get("", response_model=ExpenseListResponse, status_code=status.HTTP_200_OK)
def list_expenses(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    category_id: UUID | None = Query(default=None),
    paymethod_id: UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user_id: UUID = Depends(get_current_user_id),
    service: QueryExpenses = Depends(get_query_expenses),
):
    filters = ExpenseFilters(
        date_from=date_from,
        date_to=date_to,
        category_id=category_id,
        paymethod_id=paymethod_id,
    )
    try:
        expenses, total = service.list_expenses(
            current_user_id,
            filters,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    return ExpenseListResponse(
        items=[ExpenseRead.model_validate(exp) for exp in expenses],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{expense_id}", response_model=ExpenseRead, status_code=status.HTTP_200_OK)
def get_expense(
    expense_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    service: QueryExpenses = Depends(get_query_expenses),
):
    try:
        expense = service.get_expense(expense_id, current_user_id)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if expense is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found",
        )
    return ExpenseRead.model_validate(expense)


@router.patch(
    "/{expense_id}",
    response_model=ExpenseRegistrationResponse,
    status_code=status.HTTP_200_OK,
)
def update_expense(
    expense_id: UUID,
    payload: ExpenseUpdate,
    current_user_id: UUID = Depends(get_current_user_id),
    query_service: QueryExpenses = Depends(get_query_expenses),
    modify_service: ModifyExpense = Depends(get_modify_expense),
):
    try:
        existing = query_service.get_expense(expense_id, current_user_id)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found",
        )

    try:
        result = modify_service.modify_expense(expense_id, payload, current_user_id)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )

    if result.status == "Rejected":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.error or "InvalidData",
        )
    if result.status == "Failed":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=result.error or "StorageError",
        )

    return ExpenseRegistrationResponse(
        status=result.status,
        error=result.error,
        alert=result.alert,
        expense=ExpenseRead.model_validate(result.entity) if result.entity is not None else None,
    )


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    query_service: QueryExpenses = Depends(get_query_expenses),
    remove_service: RemoveExpense = Depends(get_remove_expense),
):
    try:
        existing = query_service.get_expense(expense_id, current_user_id)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found",
        )

    result = remove_service.remove_expense(expense_id, current_user_id)
    if result.status == "Rejected":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Expense not found",
        )
    if result.status == "Failed":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=result.error or "StorageError",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
