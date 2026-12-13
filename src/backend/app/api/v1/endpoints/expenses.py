from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user_id
from app.db.session import get_db
from app.schemas.expense import (
    ExpenseCreate,
    ExpenseListResponse,
    ExpenseRead,
    ExpenseRegistrationResponse,
    ExpenseUpdate,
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
    db: Session = Depends(get_db),
):

 # STUB TEMPORAL: Reemplazar con RegisterExpense(db).register_expense(payload, current_user_id)
    now = datetime.now(timezone.utc)

    # Simulamos la regla BR-02: si el gasto es >= 1,000,000 COP dispara alerta Overrun sin bloquear el 201
    alert_status = "Overrun" if payload.amount_cop >= Decimal("1000000") else None

    created_expense = ExpenseRead(
        id=uuid4(),
        category_id=payload.category_id,
        paymethod_id=payload.paymethod_id,
        amount_cop=payload.amount_cop,
        date=payload.date,
        record_state="Active",
        created_at=now,
        updated_at=now,
    )

    return ExpenseRegistrationResponse(
        status="Success",
        error=None,
        alert=alert_status,
        expense=created_expense,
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
    db: Session = Depends(get_db),
):

 # STUB TEMPORAL: Reemplazar con consulta paginada al servicio/repositorio
    return ExpenseListResponse(items=[], total=0, limit=limit, offset=offset)

@router.get("/{expense_id}", response_model=ExpenseRead, status_code=status.HTTP_200_OK)
def get_expense(
    expense_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Si el servicio devuelve None -> HTTPException(404, detail="Expense not found")
    now = datetime.now(timezone.utc)
    return ExpenseRead(
        id=expense_id,
        category_id=UUID("22222222-2222-2222-2222-222222222222"),
        paymethod_id=UUID("44444444-4444-4444-4444-444444444444"),
        amount_cop=Decimal("45000.00"),
        date=date.today(),
        record_state="Active",
        created_at=now,
        updated_at=now,
    )

@router.patch(
    "/{expense_id}",
    response_model=ExpenseRegistrationResponse,
    status_code=status.HTTP_200_OK,
)
def update_expense(
    expense_id: UUID,
    payload: ExpenseUpdate,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con ModifyExpense(db).modify_expense(expense_id, payload, current_user_id)
    now = datetime.now(timezone.utc)
    updated_expense = ExpenseRead(
        id=expense_id,
        category_id=payload.category_id or UUID("22222222-2222-2222-2222-222222222222"),
        paymethod_id=payload.paymethod_id or UUID("44444444-4444-4444-4444-444444444444"),
        amount_cop=payload.amount_cop or Decimal("45000.00"),
        date=payload.date or date.today(),
        record_state="Active",
        created_at=now,
        updated_at=now,
    )
    return ExpenseRegistrationResponse(
        status="Success",
        error=None,
        alert=None,
        expense=updated_expense,
    )

@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con RemoveExpense(db).remove_expense(expense_id, current_user_id)
    # Si result.status == "Rejected" -> HTTPException(404, detail="Expense not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)