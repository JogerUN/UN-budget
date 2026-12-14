"""Public API of the data access layer (docs/contracts/repositories.md).

Services and endpoints import only from here:

    from app.repositories import FinancialRegistryRepository, UserRepository, DuplicateError

    repo = FinancialRegistryRepository(session)
    users = UserRepository(session)

Everything else in this package (db_errors, the per-entity repositories) is internal.
"""
from app.repositories.contracts import (
    BudgetLimitStatus,
    CategoryTotal,
    ExpenseFilters,
    IncomeFilters,
    RegistrationResult,
)
from app.repositories.exceptions import (
    ConstraintViolationError,
    DuplicateError,
    ReferenceNotFoundError,
    RepositoryError,
    StorageError,
)
from app.repositories.financial_registry_repository import FinancialRegistryRepository
from app.repositories.user_repository import UserRepository

__all__ = [
    # Repositories (the two components of Deliverable 01 §2.2)
    "FinancialRegistryRepository",
    "UserRepository",
    # Exceptions (contract rule 3)
    "RepositoryError",
    "DuplicateError",
    "ConstraintViolationError",
    "ReferenceNotFoundError",
    "StorageError",
    # Auxiliary contract types
    "ExpenseFilters",
    "IncomeFilters",
    "CategoryTotal",
    "RegistrationResult",
    "BudgetLimitStatus",
]
