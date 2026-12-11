"""Componente Finance Repository (Entregable 01 §2.2).

Contrato del equipo: docs/contracts/repositories.md

    repo = FinancialRegistryRepository(session)
    repo.save(entity) / repo.save_all(entities)
    repo.budgets, repo.category_budgets, repo.categories,
    repo.paymethods, repo.expenses, repo.incomes
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import TypeVar

from sqlalchemy.orm import Session

from app.models.base import Base
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.category_budget_repository import CategoryBudgetRepository
from app.repositories.db_errors import flush_or_raise

T = TypeVar("T", bound=Base)


class FinancialRegistryRepository:
    """Punto de entrada único a los datos financieros de un usuario."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self.budgets = BudgetRepository(session)
        self.categories = CategoryRepository(session)
        self.category_budgets = CategoryBudgetRepository(session)
        # Pasos siguientes: paymethods, expenses e incomes se agregan aquí.

    def save(self, entity: T) -> T:
        """Crea o actualiza una entidad: add + flush, sin commit (reglas 1 y 4).

        Lanza DuplicateError, ConstraintViolationError, ReferenceNotFoundError
        o StorageError (regla 3).
        """
        self._session.add(entity)
        flush_or_raise(self._session, type(entity).__name__)
        return entity

    def save_all(self, entities: Sequence[T]) -> list[T]:
        """Guarda varias entidades en un solo flush.

        Ej.: save_all([budget, *category_budgets]) del diagrama 02 §1.1 (BR-01):
        si una asignación falla, no queda guardado ni el presupuesto ni las demás.
        """
        items = list(entities)
        self._session.add_all(items)
        flush_or_raise(self._session, type(items[0]).__name__ if items else "Entity")
        return items
    