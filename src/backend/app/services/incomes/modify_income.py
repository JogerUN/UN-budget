from datetime import date, datetime
from decimal import Decimal
from typing import Any, Protocol
from uuid import UUID

from app.repositories import (
    ConstraintViolationError,
    DuplicateError,
    ReferenceNotFoundError,
    RegistrationResult,
    StorageError,
)

class IncomeUpdate(Protocol):
    """Data required to modify an income."""

    source: str | None
    amount_cop: Decimal | None
    expected_date: date | None
    actual_date: date | None
    record_state: str | None
    model_fields_set: set[str]


class ModifyIncome:
    """
    Business logic for modifying an existing income.

    Supports partial updates while preserving income lifecycle rules.
    Income identity and historical metadata remain unchanged.
    """

    def __init__(
        self,
        repo: Any,
        scheduled_income_state: Any,
        received_income_state: Any,
        deleted_income_state: Any,
    ) -> None:
        self.repo = repo
        self.scheduled_income_state = scheduled_income_state
        self.received_income_state = received_income_state
        self.deleted_income_state = deleted_income_state

    def modify_income(
        self,
        income_id: UUID,
        data: IncomeUpdate,
        user_id: UUID,
    ) -> RegistrationResult:
        """Modify an income belonging to the authenticated user."""

        # 1. Validate identifiers and update fields.
        if not isinstance(income_id, UUID) or not isinstance(user_id, UUID):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        fields_set = getattr(data, "model_fields_set", None)

        if not isinstance(fields_set, set):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        allowed_fields = {
            "source",
            "amount_cop",
            "expected_date",
            "actual_date",
            "record_state",
        }

        if not fields_set.issubset(allowed_fields):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        # 2. Retrieve income belonging to the authenticated user.
        try:
            income = self.repo.incomes.get_by_id(income_id, user_id)

            if (
                income is None
                or income.user_id != user_id
                or income.record_state == self.deleted_income_state
            ):
                return RegistrationResult(
                    status="Rejected",
                    error="InvalidData",
                )

            if income.record_state not in {
                self.scheduled_income_state,
                self.received_income_state,
            }:
                return RegistrationResult(
                    status="Rejected",
                    error="InvalidData",
                )

        except ReferenceNotFoundError:
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        except StorageError:
            return RegistrationResult(
                status="Failed",
                error="StorageError",
            )

        # 3. Resolve the resulting values.
        source = (
            data.source
            if "source" in fields_set
            else income.source
        )
        amount = (
            data.amount_cop
            if "amount_cop" in fields_set
            else income.amount_cop
        )
        expected_date = (
            data.expected_date
            if "expected_date" in fields_set
            else income.expected_date
        )
        actual_date = (
            data.actual_date
            if "actual_date" in fields_set
            else income.actual_date
        )

        requested_state = (
            data.record_state
            if "record_state" in fields_set
            else None
        )

        # 4. Validate resulting data.
        if (
            not isinstance(source, str)
            or not source.strip()
            or len(source) > 150
            or not isinstance(amount, Decimal)
            or not amount.is_finite()
            or amount <= Decimal("0")
            or not isinstance(expected_date, date)
            or isinstance(expected_date, datetime)
            or (
                actual_date is not None
                and (
                    not isinstance(actual_date, date)
                    or isinstance(actual_date, datetime)
                )
            )
        ):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        # 5. Validate lifecycle transitions.
        current_state = income.record_state

        if requested_state is None:
            target_state = current_state
        elif requested_state == "Scheduled":
            target_state = self.scheduled_income_state
        elif requested_state == "Received":
            target_state = self.received_income_state
        else:
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        # Received incomes cannot return to Scheduled.
        if (
            current_state == self.received_income_state
            and target_state == self.scheduled_income_state
        ):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        # Scheduled incomes cannot have an actual receipt date.
        if (
            target_state == self.scheduled_income_state
            and actual_date is not None
        ):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        # Received incomes must always have an actual receipt date.
        if (
            target_state == self.received_income_state
            and actual_date is None
        ):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        # 6. Apply only the permitted changes.
        income.source = source.strip()
        income.amount_cop = amount
        income.expected_date = expected_date
        income.actual_date = actual_date
        income.record_state = target_state

        # 7. Persist without committing the transaction.
        try:
            saved_income = self.repo.save(income)

        except (
            DuplicateError,
            ConstraintViolationError,
            ReferenceNotFoundError,
        ):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        except StorageError:
            return RegistrationResult(
                status="Failed",
                error="StorageError",
            )

        return RegistrationResult(status="Success", entity=saved_income)
