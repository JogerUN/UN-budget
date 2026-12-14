from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.deps import (
    get_finance_repo,
    get_modify_income,
    get_program_income,
    get_register_income,
    get_remove_income,
)
from app.core.security import get_current_user_id
from app.models import IncomeState as IncomeStateEnum
from app.repositories.contracts import IncomeFilters
from app.repositories.exceptions import StorageError
from app.repositories.financial_registry_repository import FinancialRegistryRepository
from app.schemas.income import (
    IncomeCreate,
    IncomeListResponse,
    IncomeRead,
    IncomeRegistrationResponse,
    IncomeState,
    IncomeUpdate,
)
from app.services.incomes import (
    ModifyIncome,
    ProgramIncome,
    RegisterIncome,
    RemoveIncome,
)

router = APIRouter(prefix="/incomes", tags=["Incomes"])


@router.post(
    "",
    response_model=IncomeRegistrationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_income(
    payload: IncomeCreate,
    current_user_id: UUID = Depends(get_current_user_id),
    register_service: RegisterIncome = Depends(get_register_income),
    program_service: ProgramIncome = Depends(get_program_income),
):
    if payload.actual_date is not None:
        result = register_service.register_income(payload, current_user_id)
    else:
        result = program_service.program_income(payload, current_user_id)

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

    return IncomeRegistrationResponse(
        status=result.status,
        error=result.error,
        alert=result.alert,
        income=IncomeRead.model_validate(result.entity) if result.entity is not None else None,
    )


@router.get("", response_model=IncomeListResponse, status_code=status.HTTP_200_OK)
def list_incomes(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    record_state: IncomeState | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user_id: UUID = Depends(get_current_user_id),
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
):
    if date_from is not None and date_to is not None and date_from > date_to:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="date_from cannot be later than date_to",
        )

    filters = IncomeFilters(
        date_from=date_from,
        date_to=date_to,
        record_state=IncomeStateEnum(record_state) if record_state is not None else None,
    )
    try:
        incomes = repo.incomes.list_by_user(
            current_user_id,
            filters,
            limit=limit,
            offset=offset,
        )
        total = repo.incomes.count_by_user(current_user_id, filters)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    return IncomeListResponse(
        items=[IncomeRead.model_validate(inc) for inc in incomes],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{income_id}", response_model=IncomeRead, status_code=status.HTTP_200_OK)
def get_income(
    income_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
):
    try:
        income = repo.incomes.get_by_id(income_id, current_user_id)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if income is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Income not found",
        )
    return IncomeRead.model_validate(income)


@router.patch(
    "/{income_id}",
    response_model=IncomeRegistrationResponse,
    status_code=status.HTTP_200_OK,
)
def update_income(
    income_id: UUID,
    payload: IncomeUpdate,
    current_user_id: UUID = Depends(get_current_user_id),
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
    modify_service: ModifyIncome = Depends(get_modify_income),
):
    try:
        existing = repo.incomes.get_by_id(income_id, current_user_id)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Income not found",
        )

    result = modify_service.modify_income(income_id, payload, current_user_id)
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

    return IncomeRegistrationResponse(
        status=result.status,
        error=result.error,
        alert=result.alert,
        income=IncomeRead.model_validate(result.entity) if result.entity is not None else None,
    )


@router.delete("/{income_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_income(
    income_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
    remove_service: RemoveIncome = Depends(get_remove_income),
):
    try:
        existing = repo.incomes.get_by_id(income_id, current_user_id)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Income not found",
        )

    result = remove_service.remove_income(income_id, current_user_id)
    if result.status == "Rejected":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Income not found",
        )
    if result.status == "Failed":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=result.error or "StorageError",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
