from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user_id
from app.db.session import get_db
from app.schemas.category import (
    CategoryCreate,
    CategoryRead,
    CategoryType,
    CategoryUpdate,
)

router = APIRouter(prefix="/categories", tags=["Categories"])

@router.get("", 
    response_model=list[CategoryRead],
    status_code=status.HTTP_200_OK
)
def list_categories(
    category_type: CategoryType | None = Query(default=None),
    only_active: bool = Query(default=True),
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con BudgetRegister(db).get_categories(...) de David
    sample = [
        CategoryRead(
            id=UUID("22222222-2222-2222-2222-222222222222"),
            name="Alimentación",
            type="Need",
            is_custom=False,
            is_active=True,
        ),
        CategoryRead(
            id=UUID("33333333-3333-3333-3333-333333333333"),
            name="Entretenimiento",
            type="Want",
            is_custom=True,
            is_active=True,
        ),
    ]
    if category_type:
        sample = [c for c in sample if c.type == category_type]
    if only_active:
        sample = [c for c in sample if c.is_active]
    return sample


@router.post("",
    response_model=CategoryRead, 
    status_code=status.HTTP_201_CREATED
)
def create_category(
    payload: CategoryCreate,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con BudgetRegister(db).AddCategory(...) de David
    # Nota: Cuando se integre David, si existe nombre activo duplicado -> HTTPException(409)
    return CategoryRead(
        id=uuid4(),
        name=payload.name,
        type=payload.type,
        is_custom=True,
        is_active=True,
    )

@router.patch("/{category_id}", 
    response_model=CategoryRead, 
    status_code=status.HTTP_200_OK
)
def update_category(
    category_id: UUID,
    payload: CategoryUpdate,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con BudgetRegister(db).ModifyCategory(...) de David
    return CategoryRead(
        id=category_id,
        name=payload.name or "Categoría Actualizada",
        type=payload.type or "Need",
        is_custom=True,
        is_active=True,
    )

@router.delete("/{category_id}", 
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_category(
    category_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):

# STUB TEMPORAL: Reemplazar con BudgetRegister(db).RemoveCategory(...) de David
    # Ejemplo de regla BR-05: si intenta borrar la categoría por defecto, rechazar con 400
    if category_id == UUID("22222222-2222-2222-2222-222222222222"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete default category",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)