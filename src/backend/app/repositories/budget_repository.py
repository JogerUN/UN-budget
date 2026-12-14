"""repo.budgets — monthly budgets in COP (REQ-01).

Team contract: docs/contracts/repositories.md, section ``repo.budgets``.
Used by BudgetService, DefineBudget, ModifyBudget and RemoveBudget.
Not instantiated directly: use it as ``FinancialRegistryRepository(session).budgets``.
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
        """Return the user's budget, or None if it does not exist or belongs to another user.

        with_allocations=True also loads its CategoryBudget rows and the Category
        of each one (used by ModifyBudget: Budget.add_or_update_category_limit
        reads category_budget.category).

        Rules:
            - Need-01 / contract rule 5: filtered by user_id. Another user's budget
              looks exactly like a missing one.
            - Contract rule 2: None when not found (the caller maps it to 404).
        """
        stmt = select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id)
        if with_allocations:
            stmt = stmt.options(_allocations_with_category())
        with storage_errors("Budget"):
            return self._session.scalars(stmt).one_or_none()

    def get_by_period(self, user_id: UUID, month: int, year: int) -> Budget | None:
        """Return the user's budget for that month and year, or None.

        Backs BudgetService.get_budget(user_id, month, year) (diagram 1.1, step 2).
        Always loads the allocations and their categories: when the budget exists,
        REQ-01 shows it for editing (main flow, step 2).

        Rules:
            - REQ-01 AC-01.2: one budget per user and month. BudgetService checks
              this first; UNIQUE (user_id, month, year) is the second line of
              defense (a concurrent duplicate raises DuplicateError on save_all).
            - Need-01 / contract rule 5: filtered by user_id.
            - Validating month 1-12 belongs to BudgetService (diagram 1.1, ValueError);
              an invalid month just returns None here.
        """
        stmt = (
            select(Budget)
            .where(Budget.user_id == user_id, Budget.month == month, Budget.year == year)
            .options(_allocations_with_category())
        )
        with storage_errors("Budget"):
            return self._session.scalars(stmt).one_or_none()

    def list_by_user(self, user_id: UUID, *, year: int | None = None) -> list[Budget]:
        """Return the user's budgets, newest first (year and month descending).

        Allocations are not loaded; use get_by_id(..., with_allocations=True) for them.

        Rules:
            - REQ-01: the user can consult their budgets.
            - Need-01 / contract rule 5: filtered by user_id (another user's id
              returns an empty list).
        """
        stmt = select(Budget).where(Budget.user_id == user_id)
        if year is not None:
            stmt = stmt.where(Budget.year == year)
        stmt = stmt.order_by(Budget.year.desc(), Budget.month.desc())
        with storage_errors("Budget"):
            return list(self._session.scalars(stmt))

    def delete(self, budget: Budget) -> None:
        """Physically delete a budget and, by cascade, its CategoryBudget rows.

        ``budget`` must come from get_by_id(budget_id, user_id), which already
        checked the owner. Raises StorageError.

        Rules:
            - Contract rule 4: only budgets and category_budgets are physically
              deleted; financial records (expenses, incomes) never are (REQ-11).
            - Budget "1" *-- "1..*" CategoryBudget is a composition (Deliverable 01
              §3.2): its allocations go with it (ORM cascade + ON DELETE CASCADE).
        """
        self._session.delete(budget)
        flush_delete_or_raise(self._session, "Budget")


def _allocations_with_category():
    """Loader option: the budget's allocations and the category of each one (2 SELECTs)."""
    return selectinload(Budget.category_budgets).selectinload(CategoryBudget.category)
