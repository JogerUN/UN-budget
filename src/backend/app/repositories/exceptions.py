"""Exceptions raised by the UN-Budget repositories.

Team contract: docs/contracts/repositories.md (consumption rule 3).
This is the only definition of these classes; contracts.py re-exports them so
``except DuplicateError`` works no matter which module it was imported from.
"""
from __future__ import annotations


class RepositoryError(Exception):
    """Base class of every exception raised by a repository.

    ``entity`` is the model that failed (e.g. "CategoryBudget") and ``field`` the
    column(s) or constraint involved, so a service can tell the user which value
    to fix (REQ-01, acceptance criteria scenario 2).
    """

    def __init__(self, entity: str, field: str | None = None, message: str = "") -> None:
        self.entity = entity
        self.field = field
        super().__init__(message or f"{entity}: {field or 'error'}")


class DuplicateError(RepositoryError):
    """A UNIQUE constraint was violated (email, category/payment method name, budget of the month).

    Contract rule 3: services map it to RegistrationResult(status="Rejected", error="InvalidData").
    """


class ConstraintViolationError(RepositoryError):
    """A CHECK or NOT NULL constraint was violated, or the value does not fit its column
    (amount <= 0, Received without actual_date, amount outside NUMERIC(14, 2)...).

    Contract rule 3: services map it to RegistrationResult(status="Rejected", error="InvalidData").
    """


class ReferenceNotFoundError(RepositoryError):
    """A foreign key points to a row that does not exist.

    Contract rule 3: services map it to RegistrationResult(status="Rejected", error="InvalidData").
    """


class StorageError(RepositoryError):
    """Database failure not caused by the data (connection lost, timeout...).

    Contract rule 3: services map it to RegistrationResult(status="Failed", error="StorageError"),
    or to RuntimeError in BudgetService.define_monthly_budget.
    """
