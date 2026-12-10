"""CATEGORY_BUDGET — monetary limit of one category inside one budget.

Deliverable 02 §2.2 and Deliverable 01 §3.2 (CategoryBudget).
"""
from __future__ import annotations

import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Numeric, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.budget import Budget
    from app.models.category import Category


class CategoryBudget(Base):
    __tablename__ = "category_budget"
    __table_args__ = (
        UniqueConstraint("budget_id", "category_id"),
        CheckConstraint("allocated_amount >= 0", name="allocated_amount_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    budget_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("budget.id", ondelete="CASCADE"), nullable=False
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("category.id"), nullable=False
    )
    allocated_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2, asdecimal=True), nullable=False
    )

    budget: Mapped[Budget] = relationship(back_populates="category_budgets")
    category: Mapped[Category] = relationship(back_populates="category_budgets")

    # --- Deliverable 01 §3.2 (CategoryBudget) ---
    def get_allocated_amount(self) -> Decimal:
        return self.allocated_amount

    def set_allocated_amount(self, amount: Decimal) -> None:
        self.allocated_amount = amount

    def __repr__(self) -> str:
        return (
            f"<CategoryBudget budget_id={self.budget_id} "
            f"category_id={self.category_id} amount={self.allocated_amount}>"
        )