"""Declarative base shared by every ORM model of UN-Budget.

If the project already defines a ``Base`` in another module (e.g. ``app/db``),
delete this file and import that one in the models instead: every model must
inherit from the same ``Base`` so ``Base.metadata`` and Alembic see all tables.
"""
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase
# Deterministic constraint names, so Alembic migrations are stable and the
# repository can recognise which constraint failed (DuplicateError, etc.).
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)