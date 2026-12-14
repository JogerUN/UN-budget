from typing import Any
from uuid import UUID

from app.services.results import RegistrationResult


class RemoveIncome:
    """
    Business logic for logically removing an income.

    The income remains in the database for historical purposes.
    """

    def __init__(
        self,
        repo: Any,
        deleted_income_state: Any,
        invalid_data_exceptions: tuple[type[Exception], ...] = (),
    ) -> None:
        self.repo = repo
        self.deleted_income_state = deleted_income_state
        self.invalid_data_exceptions = invalid_data_exceptions

    def remove_income(
        self,
        income_id: UUID,
        user_id: UUID,
    ) -> RegistrationResult:
        """Logically remove an income belonging to the authenticated user."""

        if not isinstance(income_id, UUID) or not isinstance(user_id, UUID):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        try:
            income = self.repo.incomes.get_by_id(income_id, user_id)

            if income is None:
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

        income.record_state = self.deleted_income_state

        try:
            saved_income = self.repo.save(income)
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

        return RegistrationResult(status="Success", entity=saved_income)
