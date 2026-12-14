from datetime import date as DateType, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

class ExpenseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: UUID
    paymethod_id: UUID
    amount_cop: Decimal = Field(..., gt=0, max_digits=14, decimal_places=2)
    date: DateType

class ExpenseUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: UUID | None = None
    paymethod_id: UUID | None = None
    amount_cop: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)
    date: DateType | None = None

class ExpenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category_id: UUID
    paymethod_id: UUID
    amount_cop: Decimal
    date: DateType
    record_state: Literal["Active", "Deleted"]
    created_at: datetime
    updated_at: datetime

class ExpenseRegistrationResponse(BaseModel):
    status: Literal["Success", "Rejected", "Failed"]
    error: str | None = None
    alert: Literal["Overrun"] | None = None
    expense: ExpenseRead | None = None

class ExpenseListResponse(BaseModel):
    items: list[ExpenseRead]
    total: int
    limit: int
    offset: int
    