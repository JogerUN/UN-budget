from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import DEV_TEST_USER_ID, get_current_user_id
from app.db.session import get_db
from app.schemas.auth import LoginRequest, TokenResponse, UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
):
    # STUB TEMPORAL: Reemplazar con servicio de registro + copia de categorías por defecto (BR-04)
    return UserRead(
        id=DEV_TEST_USER_ID,
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=payload.email,
        registration_date=datetime.now(timezone.utc),
    )


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
def login_user(
    payload: LoginRequest,
    db: Session = Depends(get_db),
):
    # STUB TEMPORAL: Reemplazar con verificación de contraseña y firma JWT real
    return TokenResponse(access_token="dev-fake-jwt-token", token_type="bearer")


@router.get("/me", response_model=UserRead, status_code=status.HTTP_200_OK)
def get_current_user_profile(
    current_user_id: UUID = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    # STUB TEMPORAL: Reemplazar con UserRepository(db).get_by_id(current_user_id)
    return UserRead(
        id=current_user_id,
        first_name="Joger",
        last_name="Munoz",
        email="joger@unbudget.example.com",
        registration_date=datetime.now(timezone.utc),
    )