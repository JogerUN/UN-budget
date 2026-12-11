"""repo.budgets — presupuestos mensuales en COP (REQ-01).

Contrato del equipo: docs/contracts/repositories.md, sección ``repo.budgets``.
Lo usan BudgetService, DefineBudget, ModifyBudget y RemoveBudget.
No se instancia directamente: se usa como ``FinancialRegistryRepository(session).budgets``.
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Budget, CategoryBudget
from app.repositories.db_errors import flush_delete_or_raise, storage_errors


class BudgetRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(
        self, budget_id: UUID, user_id: UUID, *, with_allocations: bool = False
    ) -> Budget | None:
        """Presupuesto del usuario, o None si no existe o es de otro usuario (reglas 2 y 5)."""
        stmt = select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id)
        if with_allocations:
            stmt = stmt.options(_allocations_with_category())
        with storage_errors("Budget"):
            return self._session.scalars(stmt).one_or_none()

    def get_by_period(self, user_id: UUID, month: int, year: int) -> Budget | None:
        """Respalda BudgetService.get_budget(user_id, month, year) y AC-01.2.

        Trae las asignaciones y sus categorías: si el presupuesto existe, el
        REQ-01 (flujo principal, paso 2) lo muestra para editarlo.
        """
        stmt = (
            select(Budget)
            .where(Budget.user_id == user_id, Budget.month == month, Budget.year == year)
            .options(_allocations_with_category())
        )
        with storage_errors("Budget"):
            return self._session.scalars(stmt).one_or_none()

    def list_by_user(self, user_id: UUID, *, year: int | None = None) -> list[Budget]:
        """Presupuestos del usuario: año y mes descendentes. Sin asignaciones."""
        stmt = select(Budget).where(Budget.user_id == user_id)
        if year is not None:
            stmt = stmt.where(Budget.year == year)
        stmt = stmt.order_by(Budget.year.desc(), Budget.month.desc())
        with storage_errors("Budget"):
            return list(self._session.scalars(stmt))

    def delete(self, budget: Budget) -> None:
        """Borrado físico; sus CategoryBudget se borran en cascada. Lanza StorageError.

        ``budget`` debe venir de get_by_id(budget_id, user_id): así ya se validó el dueño.
        """
        self._session.delete(budget)
        flush_delete_or_raise(self._session, "Budget")


def _allocations_with_category():
    """Opción de carga: asignaciones del presupuesto y la categoría de cada una (2 SELECT)."""
    return selectinload(Budget.category_budgets).selectinload(CategoryBudget.category)