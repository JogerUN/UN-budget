from typing import Any
from uuid import UUID

from app.services.results import RegistrationResult


class RemoveExpense:
    """
    Business logic for logically removing an expense.

    The expense remains in the database for historical purposes.
    """

    def __init__(
        self,
        repo: Any,
        deleted_expense_state: Any,
        invalid_data_exceptions: tuple[type[Exception], ...] = (),
    ) -> None:
        self.repo = repo
        self.deleted_expense_state = deleted_expense_state
        self.invalid_data_exceptions = invalid_data_exceptions

    def remove_expense(
        self,
        expense_id: UUID,
        user_id: UUID,
    ) -> RegistrationResult:
        """Logically remove an expense belonging to the authenticated user."""

        if not isinstance(expense_id, UUID) or not isinstance(user_id, UUID):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        try:
            expense = self.repo.expenses.get_by_id(expense_id, user_id)

            if expense is None:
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

        expense.record_state = self.deleted_expense_state

        try:
            saved_expense = self.repo.save(expense)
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

        return RegistrationResult(status="Success", entity=saved_expense)
