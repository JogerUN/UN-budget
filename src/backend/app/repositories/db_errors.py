"""Translates SQLAlchemy/PostgreSQL errors into the exceptions of the contract.

Internal to app/repositories (consumption rule 3 of docs/contracts/repositories.md).
Services never import this module: they only catch the exceptions in
app/repositories/exceptions.py.

SQLSTATE codes: https://www.postgresql.org/docs/current/errcodes-appendix.html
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
DATA_EXCEPTION_CLASS = "22"  # 22003 NUMERIC(14, 2) overflow, 22P02 value outside the enum, ...


def flush_or_raise(session: Session, entity: str) -> None:
    """session.flush() that turns any failure into an exception of the contract.

    Rules:
        - Contract rule 1: flush only. Commit/rollback belong to get_db.
        - Contract rule 3: raises DuplicateError, ConstraintViolationError,
          ReferenceNotFoundError or StorageError.
    """
    try:
        session.flush()
    except SQLAlchemyError as exc:
        raise translate_db_error(exc, entity) from exc


def flush_delete_or_raise(session: Session, entity: str) -> None:
    """Flush of a physical delete: any failure is a StorageError.

    Nothing references budget or category_budget rows except through
    ON DELETE CASCADE, so a failed delete is always an infrastructure problem.
    """
    try:
        session.flush()
    except SQLAlchemyError as exc:
        raise StorageError(entity, None, _primary_message(exc)) from exc


def translate_db_error(exc: SQLAlchemyError, entity: str) -> RepositoryError:
    """Pick the exception of the contract from the SQLSTATE returned by PostgreSQL.

    A flush sends every pending change of the session, so the failing table may
    not be the one of ``entity``; the table reported by PostgreSQL wins.
    """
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
            # Class 22 is caused by the data too (e.g. an amount that does not fit
            # NUMERIC(14, 2)), so it is not a StorageError.
            return ConstraintViolationError(entity, field, message)
        return StorageError(entity, None, message)

    if isinstance(exc, StatementError):
        # Failed in Python before reaching PostgreSQL (e.g. a value that is not in the Enum, BR-05).
        return ConstraintViolationError(entity, None, str(exc.orig))

    return StorageError(entity, None, type(exc).__name__)


@contextmanager
def storage_errors(entity: str) -> Generator[None]:
    """For read queries: any database failure comes out as StorageError.

    The contract only lists exceptions for save/save_all; this keeps services
    from importing SQLAlchemy when a read fails (persistence isolation, Deliverable 01).
    """
    try:
        yield
    except SQLAlchemyError as exc:
        raise StorageError(entity, None, _primary_message(exc)) from exc


def _primary_message(exc: SQLAlchemyError) -> str:
    """PostgreSQL's primary message, without the DETAIL line (it carries the user's values)."""
    diag = getattr(getattr(exc, "orig", None), "diag", None)
    return getattr(diag, "message_primary", None) or type(exc).__name__


@lru_cache(maxsize=1)
def _entity_by_table() -> dict[str, str]:
    """{"category_budget": "CategoryBudget", ...}, built from the models in app/models."""
    return {
        getattr(mapper.local_table, "name"): mapper.class_.__name__
        for mapper in Base.registry.mappers
    }


def _constraint_columns(table: str | None, constraint: str | None) -> str | None:
    """Columns of the constraint that failed: "email", "user_id, month, year"...

    Works because NAMING_CONVENTION (app/models/base.py) gives every constraint
    the same name in the model and in PostgreSQL. If the constraint has no
    columns of its own (a CHECK written as text), its name is returned instead.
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
