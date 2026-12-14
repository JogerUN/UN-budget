from __future__ import annotations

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

class IncomeInput(Protocol):
    """Data required to program a future income."""

    source: str
    amount_cop: Decimal
    expected_date: date
    actual_date: date | None


class ProgramIncome:
    """
    Business logic for scheduling future incomes.

    Receives data compatible with Joger's IncomeCreate schema,
    constructs Samuel's Income ORM entity and coordinates persistence.
    """

    def __init__(
        self,
        repo: Any,
        income_model: Any,
        scheduled_income_state: Any,
    ) -> None:
        self.repo = repo
        self.income_model = income_model
        self.scheduled_income_state = scheduled_income_state

    def program_income(
        self,
        data: IncomeInput,
        user_id: UUID,
    ) -> RegistrationResult:
        """Validate and persist a scheduled income."""

        # 1. Validate authenticated user context.
        if not isinstance(user_id, UUID):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        # 2. Extract and validate input data.
        source = getattr(data, "source", None)
        amount = getattr(data, "amount_cop", None)
        expected_date = getattr(data, "expected_date", None)
        actual_date = getattr(data, "actual_date", None)

        if (
            not isinstance(source, str)
            or not source.strip()
            or len(source) > 150
            or not isinstance(amount, Decimal)
            or not amount.is_finite()
            or amount <= Decimal("0")
            or not isinstance(expected_date, date)
            or isinstance(expected_date, datetime)
            or actual_date is not None
        ):
            return RegistrationResult(
                status="Rejected",
                error="InvalidData",
            )

        # 3. Construct Samuel's Income entity.
        try:
            new_income = self.income_model(
                user_id=user_id,
                source=source.strip(),
                amount_cop=amount,
                expected_date=expected_date,
                actual_date=None,
                record_state=self.scheduled_income_state,
            )

        except Exception:
            return RegistrationResult(
                status="Failed",
                error="StorageError",
            )

        # 4. Persist through Samuel's FinancialRegistryRepository.
        # The repository performs flush, not commit.
        try:
            self.repo.save(new_income)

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

        # 5. Return standardized result with the persisted income
        # (id and timestamps are populated after save).
        return RegistrationResult(status="Success", entity=new_income)
