from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.category import CategoryType

class CategoryAllocationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category_id: UUID
    allocated_amount: Decimal = Field(..., ge=0, max_digits=14, decimal_places=2)

class BudgetDefineRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    month: int = Field(..., ge=1, le=12)
    year: int = Field(..., ge=2000, le=2100)
    allocations: list[CategoryAllocationInput] = Field(..., min_length=1)

class BudgetUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    allocations: list[CategoryAllocationInput] = Field(..., min_length=1)

class CategoryBudgetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    category_id: UUID
    category_name: str
    category_type: CategoryType
    allocated_amount: Decimal

class BudgetSummaryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    month: int
    year: int
    currency: Literal["COP"]
    total_budgeted: Decimal
    created_at: datetime

class BudgetRead(BudgetSummaryRead):
    allocations: list[CategoryBudgetRead]
