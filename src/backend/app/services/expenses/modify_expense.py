from datetime import date, datetime
from decimal import Decimal
from typing import Any, Protocol
from uuid import UUID

from app.services.results import RegistrationResult


class ExpenseUpdate(Protocol):
    """Data required to modify an expense."""

    category_id: UUID
    paymethod_id: UUID
    amount_cop: Decimal
    date: date


class ModifyExpense:
    """
    Business logic for modifying an existing expense.

    Only category, payment method, amount and date can be modified.
    The expense identity and historical metadata remain unchanged.
    """

    def __init__(
        self,
        repo: Any,
        balance_manager: Any,
        active_expense_state: Any,
        invalid_data_exceptions: tuple[type[Exception], ...] = (),
    ) -> None:
        self.repo = repo
        self.balance_manager = balance_manager
        self.active_expense_state = active_expense_state
        self.invalid_data_exceptions = invalid_data_exceptions

    def modify_expense(
        self,
        expense_id: UUID,
        data: ExpenseUpdate,
        user_id: UUID,
    ) -> RegistrationResult:
        """Modify an active expense belonging to the authenticated user."""

        if not isinstance(expense_id, UUID) or not isinstance(user_id, UUID):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        amount = getattr(data, "amount_cop", None)
        category_id = getattr(data, "category_id", None)
        paymethod_id = getattr(data, "paymethod_id", None)
        expense_date = getattr(data, "date", None)

        if (
            not isinstance(amount, Decimal)
            or not amount.is_finite()
            or amount <= Decimal("0")
            or not isinstance(category_id, UUID)
            or not isinstance(paymethod_id, UUID)
            or not isinstance(expense_date, date)
            or isinstance(expense_date, datetime)
        ):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        try:
            expense = self.repo.expenses.get_by_id(expense_id, user_id)

            if (
                expense is None
                or expense.user_id != user_id
                or expense.record_state != self.active_expense_state
            ):
                return RegistrationResult(
                    status="Rejected",
                    error="InvalidData",
                )

            category = self.repo.categories.get_by_id(category_id, user_id)

            if (
                category is None
                or category.user_id != user_id
                or not category.is_active
            ):
                return RegistrationResult(
                    status="Rejected",
                    error="InvalidData",
                )

            paymethod = self.repo.paymethods.get_by_id(
                paymethod_id,
                user_id,
            )

            if (
                paymethod is None
                or paymethod.user_id != user_id
                or not paymethod.is_active
            ):
                return RegistrationResult(
                    status="Rejected",
                    error="InvalidData",
                )

        except Exception as exc:
            if isinstance(exc, self.invalid_data_exceptions):
                return RegistrationResult(
                    status="Rejected",
                    error="InvalidData",
                )

            return RegistrationResult(
                status="Failed",
                error="StorageError",
            )

        expense.category_id = category_id
        expense.paymethod_id = paymethod_id
        expense.amount_cop = amount
        expense.date = expense_date

        try:
            self.repo.save(expense)

        except Exception as exc:
            if isinstance(exc, self.invalid_data_exceptions):
                return RegistrationResult(
                    status="Rejected",
                    error="InvalidData",
                )

            return RegistrationResult(
                status="Failed",
                error="StorageError",
            )

        budget_status = self.balance_manager.verify_category_limit(
            user_id,
            category_id,
            amount,
        )

        return RegistrationResult(
            status="Success",
            alert="Overrun" if budget_status.is_overrun else None,
        )
