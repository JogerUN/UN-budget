from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.deps import get_paymethod_service
from app.core.security import get_current_user_id
from app.repositories.exceptions import DuplicateError, StorageError
from app.schemas.paymethod import (
    PayMethodCreate,
    PayMethodRead,
    PayMethodType,
    PayMethodUpdate,
)
from app.services.paymethods import PayMethodService

router = APIRouter(prefix="/paymethods", tags=["Payment Methods"])


@router.get("", response_model=list[PayMethodRead], status_code=status.HTTP_200_OK)
def list_paymethods(
    paymethod_type: PayMethodType | None = Query(default=None),
    only_active: bool = Query(default=True),
    current_user_id: UUID = Depends(get_current_user_id),
    service: PayMethodService = Depends(get_paymethod_service),
):
    try:
        paymethods = service.list_paymethods(
            current_user_id,
            paymethod_type=paymethod_type,
            only_active=only_active,
        )
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    return [PayMethodRead.model_validate(pm) for pm in paymethods]


@router.post("", response_model=PayMethodRead, status_code=status.HTTP_201_CREATED)
def create_paymethod(
    payload: PayMethodCreate,
    current_user_id: UUID = Depends(get_current_user_id),
    service: PayMethodService = Depends(get_paymethod_service),
):
    try:
        paymethod = service.create_paymethod(
            current_user_id,
            name=payload.name,
            paymethod_type=payload.type,
        )
    except DuplicateError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A payment method with this name already exists",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    return PayMethodRead.model_validate(paymethod)


@router.patch("/{paymethod_id}", response_model=PayMethodRead, status_code=status.HTTP_200_OK)
def update_paymethod(
    paymethod_id: UUID,
    payload: PayMethodUpdate,
    current_user_id: UUID = Depends(get_current_user_id),
    service: PayMethodService = Depends(get_paymethod_service),
):
    try:
        paymethod = service.update_paymethod(
            paymethod_id,
            current_user_id,
            name=payload.name,
            paymethod_type=payload.type,
            is_active=payload.is_active,
        )
    except DuplicateError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A payment method with this name already exists",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if paymethod is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment method not found",
        )
    return PayMethodRead.model_validate(paymethod)


@router.delete("/{paymethod_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_paymethod(
    paymethod_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    service: PayMethodService = Depends(get_paymethod_service),
):
    try:
        paymethod = service.deactivate_paymethod(paymethod_id, current_user_id)
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if paymethod is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment method not found",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
