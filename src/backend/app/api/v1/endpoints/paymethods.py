from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user_id
from app.db.session import get_db
from app.schemas.paymethod import (
    PayMethodCreate,
    PayMethodRead,
    PayMethodType,
    PayMethodUpdate,
)

router = APIRouter(prefix="/paymethods", tags=["Payment Methods"])

@router.get("", response_model=list[PayMethodRead], status_code=status.HTTP_200_OK)
def list_paymethods(
    paymethod_type: PayMethodType | None = Query(default=None),
    only_active: bool = Query(default=True),
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con PayMethodService(db).list_by_user(...)
    sample = [
        PayMethodRead(
            id=UUID("44444444-4444-4444-4444-444444444444"),
            name="Nequi",
            type="Digital Wallet",
            is_active=True,
        ),
        PayMethodRead(
            id=UUID("55555555-5555-5555-5555-555555555555"),
            name="Efectivo",
            type="Cash",
            is_active=True,
        ),
    ]
    if paymethod_type:
        sample = [p for p in sample if p.type == paymethod_type]
    if only_active:
        sample = [p for p in sample if p.is_active]
    return sample

@router.post("", response_model=PayMethodRead, status_code=status.HTTP_201_CREATED)
def create_paymethod(
    payload: PayMethodCreate,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con PayMethodService(db).create(...) (409 si nombre duplicado)
    return PayMethodRead(
        id=uuid4(),
        name=payload.name,
        type=payload.type,
        is_active=True,
    )

@router.patch("/{paymethod_id}", response_model=PayMethodRead, status_code=status.HTTP_200_OK)
def update_paymethod(
    paymethod_id: UUID,
    payload: PayMethodUpdate,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con PayMethodService(db).update(...)
    return PayMethodRead(
        id=paymethod_id,
        name=payload.name or "Medio de Pago Actualizado",
        type=payload.type or "Bank",
        is_active=payload.is_active if payload.is_active is not None else True,
    )

@router.delete("/{paymethod_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_paymethod(
    paymethod_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    # STUB TEMPORAL: Reemplazar con PayMethodService(db).deactivate(...)
    return Response(status_code=status.HTTP_204_NO_CONTENT)