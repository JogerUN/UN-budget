from dataclasses import dataclass
from typing import Literal


OperationStatus = Literal["Success", "Rejected", "Failed"]

OperationError = Literal["InvalidData", "StorageError"] | None

OperationAlert = Literal["Overrun"] | None


@dataclass(frozen=True, slots=True)
class RegistrationResult:
    """
    Standard result returned by Transaction Manager operations.

    Success:
        The operation was completed successfully.

    Rejected:
        Input data or business rules were not satisfied.

    Failed:
        A persistence or storage operation failed.
    """

    status: OperationStatus
    error: OperationError = None
    alert: OperationAlert = None
