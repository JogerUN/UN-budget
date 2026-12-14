from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

IncomeState = Literal["Scheduled", "Received", "Deleted"]

class IncomeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str = Field(..., min_length=1, max_length=150)
    amount_cop: Decimal = Field(..., gt=0, max_digits=14, decimal_places=2)
    expected_date: date
    actual_date: date | None = None

class IncomeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str | None = Field(default=None, min_length=1, max_length=150)
    amount_cop: Decimal | None = Field(default=None, gt=0, max_digits=14, decimal_places=2)
    expected_date: date | None = None
    actual_date: date | None = None
    record_state: Literal["Scheduled", "Received"] | None = None

class IncomeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source: str
    amount_cop: Decimal
    expected_date: date
    actual_date: date | None
    record_state: IncomeState
    created_at: datetime
    updated_at: datetime

class IncomeRegistrationResponse(BaseModel):
    status: Literal["Success", "Rejected", "Failed"]
    error: str | None = None
    alert: str | None = None
    income: IncomeRead | None = None
    
class IncomeListResponse(BaseModel):
    items: list[IncomeRead]
    total: int
    limit: int
    offset: int