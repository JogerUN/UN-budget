from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.category import CategoryType

class CategoryBalanceItem(BaseModel): 
    category_id: UUID
    category_name: str
    category_type: CategoryType
    allocated_cop: Decimal
    spent_cop: Decimal
    remaining_cop: Decimal
    is_overrun: bool

class MonthlyBalanceResponse(BaseModel):
    month: int
    year: int
    currency: Literal["COP"] = "COP"
    total_budgeted_cop: Decimal
    total_spent_cop: Decimal
    total_received_income_cop: Decimal
    total_scheduled_income_cop: Decimal
    net_balance_cop: Decimal
    categories: list[CategoryBalanceItem]