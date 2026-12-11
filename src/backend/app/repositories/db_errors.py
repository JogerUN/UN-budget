"""Traduce los errores de SQLAlchemy/PostgreSQL a las excepciones del contrato.

Uso interno de app/repositories (regla de consumo 3 de docs/contracts/repositories.md).
Los servicios nunca importan este módulo: solo capturan las excepciones de
app/repositories/exceptions.py.

Códigos SQLSTATE: https://www.postgresql.org/docs/current/errcodes-appendix.html
"""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy.exc import DBAPIError, SQLAlchemyError, StatementError
from sqlalchemy.orm import Session

from app.models import Base
from app.repositories.exceptions import (
    ConstraintViolationError,
    DuplicateError,
    ReferenceNotFoundError,
    RepositoryError,
    StorageError,
)

UNIQUE_VIOLATION = "23505"
FOREIGN_KEY_VIOLATION = "23503"
INTEGRITY_CONSTRAINT_CLASS = "23"  # 23502 NOT NULL, 23514 CHECK, ...
DATA_EXCEPTION_CLASS = "22"  # 22003 desborde de NUMERIC(14, 2), 22P02 valor fuera del enum, ...


def flush_or_raise(session: Session, entity: str) -> None:
    """session.flush() que traduce cualquier fallo a una excepción del contrato."""
    try:
        session.flush()
    except SQLAlchemyError as exc:
        raise translate_db_error(exc, entity) from exc


def flush_delete_or_raise(session: Session, entity: str) -> None:
    """Flush de un borrado físico: cualquier fallo es StorageError."""
    try:
        session.flush()
    except SQLAlchemyError as exc:
        raise StorageError(entity, None, _primary_message(exc)) from exc


def translate_db_error(exc: SQLAlchemyError, entity: str) -> RepositoryError:
    """Elige la excepción del contrato según el SQLSTATE que devolvió PostgreSQL."""
    if isinstance(exc, DBAPIError):
        diag = getattr(exc.orig, "diag", None)
        sqlstate = getattr(exc.orig, "sqlstate", None) or ""
        table = getattr(diag, "table_name", None)
        if table is not None:
            entity = _entity_by_table().get(table, entity)
        field = getattr(diag, "column_name", None) or _constraint_columns(
            table, getattr(diag, "constraint_name", None)
        )
        message = _primary_message(exc)

        if sqlstate == UNIQUE_VIOLATION:
            return DuplicateError(entity, field, message)
        if sqlstate == FOREIGN_KEY_VIOLATION:
            return ReferenceNotFoundError(entity, field, message)
        if sqlstate.startswith((INTEGRITY_CONSTRAINT_CLASS, DATA_EXCEPTION_CLASS)):
            return ConstraintViolationError(entity, field, message)
        return StorageError(entity, None, message)

    if isinstance(exc, StatementError):
        # Falló en Python antes de llegar a PostgreSQL (p. ej. un valor que no está en el Enum).
        return ConstraintViolationError(entity, None, str(exc.orig))

    return StorageError(entity, None, type(exc).__name__)

@contextmanager
def storage_errors(entity: str) -> Generator[None]:
    """Para consultas: cualquier fallo de la base de datos sale como StorageError."""
    try:
        yield
    except SQLAlchemyError as exc:
        raise StorageError(entity, None, _primary_message(exc)) from exc

def _primary_message(exc: SQLAlchemyError) -> str:
    """Mensaje principal de PostgreSQL, sin el DETAIL (que trae los valores del usuario)."""
    diag = getattr(getattr(exc, "orig", None), "diag", None)
    return getattr(diag, "message_primary", None) or type(exc).__name__


@lru_cache(maxsize=1)
def _entity_by_table() -> dict[str, str]:
    """{"category_budget": "CategoryBudget", ...} a partir de los modelos de app/models."""
    return {
        getattr(mapper.local_table, "name"): mapper.class_.__name__
        for mapper in Base.registry.mappers
    }


def _constraint_columns(table: str | None, constraint: str | None) -> str | None:
    """Columnas de la restricción que falló: "email", "user_id, month, year"...

    Funciona porque NAMING_CONVENTION (app/models/base.py) le da a cada
    restricción el mismo nombre en el modelo y en PostgreSQL. Si la restricción
    no tiene columnas propias (un CHECK escrito como texto), devuelve su nombre.
    """
    if table is None or constraint is None:
        return None
    sa_table = Base.metadata.tables.get(table)
    if sa_table is None:
        return constraint
    for item in (*sa_table.constraints, *sa_table.indexes):
        if item.name == constraint:
            columns = [column.name for column in getattr(item, "columns", ())]
            return ", ".join(columns) if columns else constraint
    return constraint
