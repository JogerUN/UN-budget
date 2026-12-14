from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.deps import get_category_service
from app.core.security import get_current_user_id
from app.repositories.exceptions import DuplicateError, StorageError
from app.schemas.category import (
    CategoryCreate,
    CategoryRead,
    CategoryType,
    CategoryUpdate,
)
from app.services.categories import CategoryService

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=list[CategoryRead], status_code=status.HTTP_200_OK)
def list_categories(
    category_type: CategoryType | None = Query(default=None),
    only_active: bool = Query(default=True),
    current_user_id: UUID = Depends(get_current_user_id),
    service: CategoryService = Depends(get_category_service),
):
    try:
        categories = service.list_categories(
            current_user_id,
            category_type=category_type,
            only_active=only_active,
        )
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    return [CategoryRead.model_validate(cat) for cat in categories]


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    current_user_id: UUID = Depends(get_current_user_id),
    service: CategoryService = Depends(get_category_service),
):
    try:
        category = service.create_category(
            current_user_id,
            name=payload.name,
            category_type=payload.type,
        )
    except DuplicateError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active category with this name already exists",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    return CategoryRead.model_validate(category)


@router.patch("/{category_id}", response_model=CategoryRead, status_code=status.HTTP_200_OK)
def update_category(
    category_id: UUID,
    payload: CategoryUpdate,
    current_user_id: UUID = Depends(get_current_user_id),
    service: CategoryService = Depends(get_category_service),
):
    try:
        category = service.update_category(
            category_id,
            current_user_id,
            name=payload.name,
            category_type=payload.type,
        )
    except DuplicateError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active category with this name already exists",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )
    return CategoryRead.model_validate(category)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: UUID,
    current_user_id: UUID = Depends(get_current_user_id),
    service: CategoryService = Depends(get_category_service),
):
    try:
        category = service.deactivate_category(category_id, current_user_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except StorageError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="StorageError",
        )
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
