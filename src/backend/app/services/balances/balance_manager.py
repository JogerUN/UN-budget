"""Balance Manager component (ADR-0006, REQ-04, REQ-06).

Computes category overrun status and monthly financial summaries on demand
from persistent transactions and budgets without storing derived balances.
"""
from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal
from uuid import UUID

from app.repositories.contracts import BudgetLimitStatus
from app.repositories.financial_registry_repository import FinancialRegistryRepository
from app.schemas.balance import CategoryBalanceItem, MonthlyBalanceResponse


def _month_bounds(month: int, year: int) -> tuple[date, date]:
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


class BalanceManager:
    def __init__(self, repo: FinancialRegistryRepository) -> None:
        self.repo = repo

    def verify_category_limit(
        self,
        user_id: UUID,
        category_id: UUID,
        amount_cop: Decimal,
        expense_date: date | None = None,
    ) -> BudgetLimitStatus:
        """Check whether spending in the expense's month exceeds the category limit.

        Runs *after* repo.save(), so repo.expenses.sum_for_category already
        includes the saved expense (do not add amount_cop again).
        Accepts optional ``expense_date`` so both RegisterExpense (4 args) and
        ModifyExpense (3 args) are supported.
        """
        target_date = expense_date or date.today()
        first_day, last_day = _month_bounds(target_date.month, target_date.year)

        budget = self.repo.budgets.get_by_period(user_id, target_date.month, target_date.year)
        if budget is None:
            return BudgetLimitStatus(is_overrun=False, alert=None)

        allocation = self.repo.category_budgets.get_by_budget_and_category(
            budget.id, category_id
        )
        if allocation is None:
            return BudgetLimitStatus(is_overrun=False, alert=None)

        spent = self.repo.expenses.sum_for_category(user_id, category_id, first_day, last_day)
        is_overrun = spent > allocation.allocated_amount
        return BudgetLimitStatus(
            is_overrun=is_overrun,
            alert="Overrun" if is_overrun else None,
        )

    def get_monthly_balance(
        self,
        user_id: UUID,
        month: int,
        year: int,
    ) -> MonthlyBalanceResponse:
        """Compute the full monthly balance and per-category comparison."""
        first_day, last_day = _month_bounds(month, year)

        budget = self.repo.budgets.get_by_period(user_id, month, year)
        spending_totals = self.repo.expenses.sum_by_category(user_id, first_day, last_day)
        total_received = self.repo.incomes.sum_received(user_id, first_day, last_day)
        total_scheduled = self.repo.incomes.sum_scheduled(user_id, first_day, last_day)

        allocated_by_cat: dict[UUID, tuple[str, str, Decimal]] = {}
        if budget is not None:
            for cb in budget.category_budgets:
                cat = cb.category
                allocated_by_cat[cb.category_id] = (
                    cat.name,
                    cat.type.value,
                    cb.allocated_amount,
                )

        spent_by_cat: dict[UUID, tuple[str, str, Decimal]] = {
            row.category_id: (
                row.category_name,
                row.category_type.value,
                row.total_amount_cop,
            )
            for row in spending_totals
        }

        all_category_ids = set(allocated_by_cat) | set(spent_by_cat)
        categories: list[CategoryBalanceItem] = []

        for category_id in all_category_ids:
            if category_id in allocated_by_cat:
                cat_name, cat_type, allocated = allocated_by_cat[category_id]
            else:
                cat_name, cat_type, _ = spent_by_cat[category_id]
                allocated = Decimal("0.00")

            spent = spent_by_cat[category_id][2] if category_id in spent_by_cat else Decimal("0.00")
            remaining = allocated - spent
            is_overrun = category_id in allocated_by_cat and spent > allocated

            categories.append(
                CategoryBalanceItem(
                    category_id=category_id,
                    category_name=cat_name,
                    category_type=cat_type,  # type: ignore[arg-type]
                    allocated_cop=allocated,
                    spent_cop=spent,
                    remaining_cop=remaining,
                    is_overrun=is_overrun,
                )
            )

        categories.sort(key=lambda item: item.category_name)

        total_budgeted = (
            budget.get_total_budgeted() if budget is not None else Decimal("0.00")
        )
        total_spent = sum((item.spent_cop for item in categories), Decimal("0.00"))
        net_balance = total_received - total_spent

        return MonthlyBalanceResponse(
            month=month,
            year=year,
            currency="COP",
            total_budgeted_cop=total_budgeted,
            total_spent_cop=total_spent,
            total_received_income_cop=total_received,
            total_scheduled_income_cop=total_scheduled,
            net_balance_cop=net_balance,
            categories=categories,
        )
