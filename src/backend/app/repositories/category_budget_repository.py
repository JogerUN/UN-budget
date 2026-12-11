"""repo.category_budgets — amount allocated to each category inside a budget (REQ-01).

Team contract: docs/contracts/repositories.md, section ``repo.category_budgets``.
Used by BudgetService, DefineBudget, ModifyBudget and BalanceManager.
Not instantiated directly: use it as ``FinancialRegistryRepository(session).category_budgets``.

Methods take budget_id without user_id: the caller already validated the Budget
with repo.budgets.get_by_id(budget_id, user_id) or get_by_period(user_id, ...)
(Need-01 / contract rule 5).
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
        """Return the allocation of that category in that budget, or None.

        Used by ModifyBudget (change one amount) and by
        BalanceManager.verify_category_limit (REQ-02).

        Rules:
            - UNIQUE (budget_id, category_id): one limit per category per budget,
              so there is never more than one match.
            - Contract rule 2: None when not found. For BalanceManager this means
              "category without a budget limit": no overrun alert (REQ-02 exception
              flow, Deliverable 02 §2.4).
        """
        stmt = select(CategoryBudget).where(
            CategoryBudget.budget_id == budget_id,
            CategoryBudget.category_id == category_id,
        )
        with storage_errors("CategoryBudget"):
            return self._session.scalars(stmt).one_or_none()

    def list_by_budget(self, budget_id: UUID) -> list[CategoryBudget]:
        """Return the budget's allocations, each with its Category loaded, ordered by category name.

        Rules:
            - REQ-01 main flow, step 4: the updated configuration is shown with the
              name and type of each category.
            - Allocations to categories deactivated later are kept: they are part
              of that budget's history (Deliverable 01 §3.3, REQ-11).
        """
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
        """Return the total allocated in the budget; Decimal("0") if it has no rows.

        Backs Budget.get_total_budgeted(). Only sees what already went through
        repo.save / repo.save_all (the session has autoflush=False).

        Rules:
            - BR-06: amounts are COP, summed exactly as NUMERIC(14, 2) and
              returned as Decimal.
        """
        stmt = select(func.sum(CategoryBudget.allocated_amount)).where(
            CategoryBudget.budget_id == budget_id
        )
        with storage_errors("CategoryBudget"):
            total = self._session.scalar(stmt)
        return total if total is not None else Decimal("0")

    def delete(self, category_budget: CategoryBudget) -> None:
        """Physically delete one allocation. Raises StorageError.

        Also removes it from budget.category_budgets, so the Budget the service
        holds in memory (and returns to the UI) stops showing it.

        Rules:
            - Contract rule 4: only budgets and category_budgets are physically deleted.
            - BR-01: a budget keeps at least one allocation. That cannot be a
              database constraint, so ModifyBudget must check it before calling this.
        """
        budget = category_budget.budget
        if category_budget in budget.category_budgets:
            budget.category_budgets.remove(category_budget)
        self._session.delete(category_budget)
        flush_delete_or_raise(self._session, "CategoryBudget")
