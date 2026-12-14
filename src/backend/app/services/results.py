"""Re-export the single RegistrationResult definition from repository contracts."""

from app.repositories.contracts import (
    BudgetLimitStatus,
    RegistrationResult,
)

__all__ = ["BudgetLimitStatus", "RegistrationResult"]
