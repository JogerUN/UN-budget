"""Budget service (Budget Management — REQ-01, BR-01, BR-06, AC-01.2)."""
from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from app.models import Budget
from app.repositories.exceptions import DuplicateError
from app.repositories.financial_registry_repository import FinancialRegistryRepository


class AllocationInput(Protocol):
    category_id: UUID
    allocated_amount: Decimal


class BudgetService:
    def __init__(self, repo: FinancialRegistryRepository) -> None:
        self.repo = repo

    def define_monthly_budget(
        self,
        user_id: UUID,
        month: int,
        year: int,
        allocations: Sequence[AllocationInput],
    ) -> Budget:
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if not allocations:
            raise ValueError("Budget must include at least one category allocation")

        existing = self.repo.budgets.get_by_period(user_id, month, year)
        if existing is not None:
            raise DuplicateError("Budget", "month,year", "Budget already exists for this period")

        budget = Budget(user_id=user_id, month=month, year=year, currency="COP")
        for item in allocations:
            if item.allocated_amount < Decimal("0"):
                raise ValueError("Allocated amount cannot be negative")
            category = self.repo.categories.get_by_id(item.category_id, user_id)
            if category is None or not category.is_active:
                raise ValueError(f"Invalid or inactive category: {item.category_id}")
            budget.add_or_update_category_limit(category, item.allocated_amount)

        self.repo.save_all([budget, *budget.category_budgets])
        return budget

    def list_budgets(self, user_id: UUID, *, year: int | None = None) -> list[Budget]:
        return self.repo.budgets.list_by_user(user_id, year=year)

    def get_budget_total(self, budget_id: UUID) -> Decimal:
        return self.repo.category_budgets.sum_allocated(budget_id)

    def get_budget_by_period(self, user_id: UUID, month: int, year: int) -> Budget | None:
        return self.repo.budgets.get_by_period(user_id, month, year)

    def get_budget(self, budget_id: UUID, user_id: UUID) -> Budget | None:
        return self.repo.budgets.get_by_id(budget_id, user_id, with_allocations=True)

    def update_budget(
        self,
        budget_id: UUID,
        user_id: UUID,
        allocations: Sequence[AllocationInput],
    ) -> Budget | None:
        if not allocations:
            raise ValueError("Budget must include at least one category allocation")
        budget = self.repo.budgets.get_by_id(budget_id, user_id, with_allocations=True)
        if budget is None:
            return None

        for item in allocations:
            if item.allocated_amount < Decimal("0"):
                raise ValueError("Allocated amount cannot be negative")
            category = self.repo.categories.get_by_id(item.category_id, user_id)
            if category is None or not category.is_active:
                raise ValueError(f"Invalid or inactive category: {item.category_id}")
            budget.add_or_update_category_limit(category, item.allocated_amount)

        self.repo.save_all([budget, *budget.category_budgets])
        return budget

    def delete_budget(self, budget_id: UUID, user_id: UUID) -> bool:
        budget = self.repo.budgets.get_by_id(budget_id, user_id)
        if budget is None:
            return False
        self.repo.budgets.delete(budget)
        return True
