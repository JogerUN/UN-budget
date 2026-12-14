from dataclasses import dataclass
from typing import Any, Literal

OperationStatus = Literal["Success", "Rejected", "Failed"]

OperationError = Literal["InvalidData", "StorageError"] | None

OperationAlert = Literal["Overrun"] | None


@dataclass(frozen=True, slots=True)
class RegistrationResult:
    """
    Standard result returned by Transaction Manager operations.
    """

    status: OperationStatus
    error: OperationError = None
    alert: OperationAlert = None
    entity: Any | None = None
