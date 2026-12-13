from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user_id
from app.db.session import get_db
from app.schemas.income import (
    IncomeCreate,
    IncomeListResponse,
    IncomeRead,
    IncomeRegistrationResponse,
    IncomeState,
    IncomeUpdate,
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
    db: Session = Depends(get_db),
):

# STUB TEMPORAL:
    # Si payload.actual_date is not None -> RegisterIncome(db).register_income(...)
    # Si payload.actual_date is None     -> ProgramIncome(db).program_income(...)
    now = datetime.now(timezone.utc)
    state: IncomeState = "Received" if payload.actual_date is not None else "Scheduled"

    created_income = IncomeRead(
        id=uuid4(),
        source=payload.source,
        amount_cop=payload.amount_cop,
        expected_date=payload.expected_date,
        actual_date=payload.actual_date,
        record_state=state,
        created_at=now,
        updated_at=now,
    )

    return IncomeRegistrationResponse(
        status="Success",
        error=None,
        alert=None,
        income=created_income,
    )


@router.get("", response_model=IncomeListResponse, status_code=status.HTTP_200_OK)
def list_incomes(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    record_state: IncomeState | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con consulta paginada al servicio/repositorio
    return IncomeListResponse(items=[], total=0, limit=limit, offset=offset)


@router.get("/{income_id}", response_model=IncomeRead, status_code=status.HTTP_200_OK)
def get_income(
    income_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Si devuelve None -> HTTPException(404)
    now = datetime.now(timezone.utc)
    return IncomeRead(
        id=income_id,
        source="Nómina",
        amount_cop=Decimal("2500000.00"),
        expected_date=date.today(),
        actual_date=date.today(),
        record_state="Received",
        created_at=now,
        updated_at=now,
    )


@router.patch(
    "/{income_id}",
    response_model=IncomeRegistrationResponse,
    status_code=status.HTTP_200_OK,
)
def update_income(
    income_id: UUID,
    payload: IncomeUpdate,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con ModifyIncome(db).modify_income(...)
    now = datetime.now(timezone.utc)
    updated_income = IncomeRead(
        id=income_id,
        source=payload.source or "Ingreso Actualizado",
        amount_cop=payload.amount_cop or Decimal("2500000.00"),
        expected_date=payload.expected_date or date.today(),
        actual_date=payload.actual_date,
        record_state=payload.record_state or ("Received" if payload.actual_date else "Scheduled"),
        created_at=now,
        updated_at=now,
    )
    return IncomeRegistrationResponse(
        status="Success",
        error=None,
        alert=None,
        income=updated_income,
    )

@router.delete("/{income_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_income(
    income_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con RemoveIncome(db).remove_income(...)
    return Response(status_code=status.HTTP_204_NO_CONTENT)