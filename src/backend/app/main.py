import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.v1.router import api_router
from app.db.session import engine
from app.models import Base

logger = logging.getLogger(__name__)


def db_disponible() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False


@asynccontextmanager
async def lifespan(app: FastAPI):
    if db_disponible():
        Base.metadata.create_all(bind=engine)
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
