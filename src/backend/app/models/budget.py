"""BUDGET — a user's monthly financial plan in COP (REQ-01).

Deliverable 02 §2.2 / §2.4 (BR-01, BR-06, AC-01.2) and Deliverable 01 §3.2 (Budget).
"""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.category_budget import CategoryBudget

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.user import User


class Budget(Base):
    __tablename__ = "budget"
    __table_args__ = (
        # REQ-01 AC-01.2: only one budget per user and month.
        UniqueConstraint("user_id", "month", "year"),
        # BR-06: amounts only in Colombian pesos.
        CheckConstraint("currency = 'COP'", name="currency_cop"),
        # Diagram 1.1 (02): a month outside 1-12 is invalid. BudgetService rejects
        # it first (ValueError); this is the database's second line of defense
        # (02 §2.4) and comes out as ConstraintViolationError.
        CheckConstraint("month BETWEEN 1 AND 12", name="month_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("user.id"), nullable=False
    )
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(
        String, nullable=False, default="COP", server_default="COP"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="budgets")
    # Budget "1" *-- "1..*" CategoryBudget (composition): deleting a budget
    # deletes its allocations (repo.budgets.delete).
    category_budgets: Mapped[list[CategoryBudget]] = relationship(
        back_populates="budget",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    # --- Deliverable 01 §3.2 (Budget) ---
    def __init__(
        self,
        user_id: uuid.UUID,
        month: int,
        year: int,
        currency: str = "COP",
        **kwargs: Any,
    ) -> None:
        super().__init__(
            user_id=user_id, month=month, year=year, currency=currency, **kwargs
        )

    def add_or_update_category_limit(self, category: Category, amount: Decimal) -> None:
        """Set the allocated amount of ``category`` in this budget.

        Updates the existing CategoryBudget of that category if there is one;
        otherwise appends a new one. Never creates two rows for the same
        category, which would violate UNIQUE (budget_id, category_id).
        """
        for category_budget in self.category_budgets:
            same_category = category_budget.category is category or (
                category_budget.category_id is not None
                and category_budget.category_id == category.id
            )
            if same_category:
                category_budget.set_allocated_amount(amount)
                return
        self.category_budgets.append(
            CategoryBudget(category=category, allocated_amount=amount)
        )

    def get_total_budgeted(self) -> Decimal:
        return sum(
            (cb.allocated_amount for cb in self.category_budgets), Decimal("0")
        )

    def __repr__(self) -> str:
        return f"<Budget id={self.id} user_id={self.user_id} {self.month}/{self.year}>"