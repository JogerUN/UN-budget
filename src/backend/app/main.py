import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.security import DEV_TEST_USER_ID
from app.db.session import SessionLocal, engine
from app.models import Base, User
from app.repositories import FinancialRegistryRepository, UserRepository
from app.services.auth import hash_password
from app.services.categories import seed_default_categories
from app.services.paymethods import seed_default_paymethods

logger = logging.getLogger(__name__)


def db_disponible() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False


def _ensure_dev_user() -> None:
    """Idempotently seed DEV_TEST_USER_ID + starter catalogs when AUTH_DEV_FALLBACK is enabled."""
    db = SessionLocal()
    try:
        users = UserRepository(db)
        finance = FinancialRegistryRepository(db)
        user = users.get_by_id(DEV_TEST_USER_ID)
        if user is None:
            user = users.get_by_email("dev@unbudget.example.com")
        if user is None:
            user = User(
                id=DEV_TEST_USER_ID,
                first_name="Usuario",
                last_name="Demo",
                email="dev@unbudget.example.com",
                password_hash=hash_password("dev-demo-not-for-prod"),
            )
            users.save(user)
        seed_default_categories(finance, user.id)
        seed_default_paymethods(finance, user.id)
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("No se pudo inicializar el usuario de desarrollo")
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if db_disponible():
        Base.metadata.create_all(bind=engine)
        if settings.AUTH_DEV_FALLBACK:
            _ensure_dev_user()
    else:
        logger.warning("La app arrancó sin conexión a la base de datos")
    yield
    engine.dispose()


app = FastAPI(
    title="UN-Budget API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)
app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
def health(response: Response):
    if db_disponible():
        return {"status": "ok", "database": "ok"}
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "degraded", "database": "unavailable"}


@app.get("/api")
def get_mensaje(response: Response):
    # Walking skeleton: the frontend (src/scripts/api-client.js) calls GET /api
    # and shows "mensaje". It only checks that PostgreSQL answers.
    if db_disponible():
        return {"mensaje": "Conexión exitosa a PostgreSQL"}
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"detail": "Base de datos PostgreSQL no disponible."}
