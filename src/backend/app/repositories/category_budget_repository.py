"""repo.category_budgets — monto asignado a cada categoría dentro de un presupuesto (REQ-01).

Contrato del equipo: docs/contracts/repositories.md, sección ``repo.category_budgets``.
Lo usan BudgetService, DefineBudget, ModifyBudget y BalanceManager.
No se instancia directamente: se usa como ``FinancialRegistryRepository(session).category_budgets``.

Recibe budget_id sin user_id: el llamador ya validó el Budget con
repo.budgets.get_by_id(budget_id, user_id) o get_by_period(user_id, ...) (regla 5).
"""
from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session, contains_eager

from app.models import Category, CategoryBudget
from app.repositories.db_errors import flush_delete_or_raise, storage_errors


class CategoryBudgetRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_budget_and_category(
        self, budget_id: UUID, category_id: UUID
    ) -> CategoryBudget | None:
        """Asignación de esa categoría en ese presupuesto, o None (regla 2)."""
        stmt = select(CategoryBudget).where(
            CategoryBudget.budget_id == budget_id,
            CategoryBudget.category_id == category_id,
        )
        with storage_errors("CategoryBudget"):
            return self._session.scalars(stmt).one_or_none()

    def list_by_budget(self, budget_id: UUID) -> list[CategoryBudget]:
        """Asignaciones del presupuesto, con su categoría ya cargada, por nombre de categoría."""
        stmt = (
            select(CategoryBudget)
            .join(CategoryBudget.category)
            .options(contains_eager(CategoryBudget.category))
            .where(CategoryBudget.budget_id == budget_id)
            .order_by(Category.name, CategoryBudget.id)
        )
        with storage_errors("CategoryBudget"):
            return list(self._session.scalars(stmt))

    def sum_allocated(self, budget_id: UUID) -> Decimal:
        """Total asignado en el presupuesto; Decimal("0") si no hay filas.

        Respalda Budget.get_total_budgeted(). Solo ve lo que ya pasó por
        repo.save / repo.save_all (la sesión tiene autoflush=False).
        """
        stmt = select(func.sum(CategoryBudget.allocated_amount)).where(
            CategoryBudget.budget_id == budget_id
        )
        with storage_errors("CategoryBudget"):
            total = self._session.scalar(stmt)
        return total if total is not None else Decimal("0")

    def delete(self, category_budget: CategoryBudget) -> None:
        """Borrado físico de una asignación. Lanza StorageError.

        También la saca de budget.category_budgets, para que el Budget que el
        servicio tiene en memoria (y devuelve a la UI) no la siga mostrando.
        """
        budget = category_budget.budget
        if category_budget in budget.category_budgets:
            budget.category_budgets.remove(category_budget)
        self._session.delete(category_budget)
        flush_delete_or_raise(self._session, "CategoryBudget")
        