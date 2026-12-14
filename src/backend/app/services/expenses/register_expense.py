from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Protocol
from uuid import UUID

from app.services.results import RegistrationResult


class ExpenseInput(Protocol):
    """Data required to register an expense."""

    category_id: UUID
    paymethod_id: UUID
    amount_cop: Decimal
    date: date


class RegisterExpense:
    """
    Business logic for registering expenses.

    Receives data compatible with Joger's ExpenseCreate schema,
    constructs Samuel's Expense ORM entity and coordinates persistence.
    """

    def __init__(
        self,
        repo: Any,
        balance_manager: Any,
        expense_model: Any,
        active_expense_state: Any,
        invalid_data_exceptions: tuple[type[Exception], ...] = (),
    ) -> None:
        self.repo = repo
        self.balance_manager = balance_manager
        self.expense_model = expense_model
        self.active_expense_state = active_expense_state
        self.invalid_data_exceptions = invalid_data_exceptions

    def register_expense(
        self,
        data: ExpenseInput,
        user_id: UUID,
    ) -> RegistrationResult:
        """Validate and persist an expense for the authenticated user."""

        # 1. Validate user context.
        if not isinstance(user_id, UUID):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        # 2. Validate input data.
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

        # 3. Retrieve and validate category.
        try:
            category = self.repo.categories.get_by_id(
                category_id,
                user_id,
            )

            if (
                category is None
                or category.user_id != user_id
                or not category.is_active
            ):
                return RegistrationResult(
                    status="Rejected",
                    error="InvalidData",
                )

            # 4. Retrieve and validate payment method.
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

        # 5. Construct Samuel's Expense entity.
        # Classification is derived from category.type.
        # Audit timestamps are managed by the database.
        try:
            new_expense = self.expense_model(
                user_id=user_id,
                category_id=category_id,
                paymethod_id=paymethod_id,
                amount_cop=amount,
                date=expense_date,
                record_state=self.active_expense_state,
            )

        except Exception:
            return RegistrationResult(
                status="Failed",
                error="StorageError",
            )

        # 6. Persist the expense.
        # Samuel's repository performs flush, not commit.
        try:
            saved_expense = self.repo.save(new_expense)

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

        # 7. Check the category budget after persistence.
        # If this operation fails, propagate the exception so the
        # transaction boundary can decide whether to roll back.
        budget_status = self.balance_manager.verify_category_limit(
            user_id,
            category_id,
            amount,
            expense_date,
        )

        # 8. Return the standardized result.
        return RegistrationResult(
            status="Success",
            alert="Overrun" if budget_status.is_overrun else None,
            entity=saved_expense,
        )
