"""Excepciones que lanzan los repositorios de UN-Budget.

Contrato del equipo: docs/contracts/repositories.md (regla de consumo 3).
Esta es la única definición de estas clases; contracts.py las reexporta para
que ``except DuplicateError`` funcione sin importar desde dónde se importe.
"""
from __future__ import annotations


class RepositoryError(Exception):
    """Base de todas las excepciones que lanza un repositorio."""

    def __init__(self, entity: str, field: str | None = None, message: str = "") -> None:
        self.entity = entity
        self.field = field
        super().__init__(message or f"{entity}: {field or 'error'}")


class DuplicateError(RepositoryError):
    """Viola un UNIQUE (email, nombre de categoría/método de pago, presupuesto del mes)."""


class ConstraintViolationError(RepositoryError):
    """Viola un CHECK o NOT NULL, o el valor no cabe en la columna
    (monto <= 0, Received sin actual_date, monto fuera de NUMERIC(14, 2)...)."""


class ReferenceNotFoundError(RepositoryError):
    """Una FK apunta a un registro que no existe."""


class StorageError(RepositoryError):
    """Fallo de la base de datos no atribuible a los datos (conexión, timeout...)."""