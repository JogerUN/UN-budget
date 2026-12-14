"""Enums of the data model (Deliverable 02 §2.2 and docs/contracts/repositories.md).

The stored value is the human-readable value ("Saving/Debt", "Digital Wallet"),
not the Python member name.
"""
import enum


class CategoryType(str, enum.Enum):
    NEED = "Need"
    WANT = "Want"
    SAVING_DEBT = "Saving/Debt"


class PayMethodType(str, enum.Enum):
    BANK = "Bank"
    CASH = "Cash"
    DIGITAL_WALLET = "Digital Wallet"


class ExpenseState(str, enum.Enum):
    ACTIVE = "Active"
    DELETED = "Deleted"


class IncomeState(str, enum.Enum):
    SCHEDULED = "Scheduled"
    RECEIVED = "Received"
    DELETED = "Deleted"


def enum_values(enum_cls: type[enum.Enum]) -> list[str]:
    """Persist enum *values* instead of member names in PostgreSQL ENUM types."""
    return [member.value for member in enum_cls]