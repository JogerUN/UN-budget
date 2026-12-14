"""EXPENSE — money spent by the user (REQ-02).

Deliverable 02 §2.2 / §2.4 and Deliverable 01 §3.2 (Expense).
- No expense_type column: the type is read from ``expense.category.type`` (BR-05).
- Soft delete only: record_state = Deleted (REQ-11).
- created_at / updated_at are assigned by the database.
"""
from __future__ import annotations

import uuid
import datetime as dt
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, DateTime, Enum, ForeignKey, Numeric, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import ExpenseState, enum_values

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.paymethod import PayMethod
    from app.models.user import User


class Expense(Base):
    __tablename__ = "expense"
    __table_args__ = (CheckConstraint("amount_cop > 0", name="amount_cop_positive"),)
    # Bring created_at/updated_at back in the same INSERT or UPDATE (RETURNING).
    # The default ("auto") only does it on INSERT; after ModifyExpense or
    # RemoveExpense, updated_at would need another query with the session open.
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("user.id"), nullable=False
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("category.id"), nullable=False
    )
    paymethod_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("paymethod.id"), nullable=False
    )
    amount_cop: Mapped[Decimal] = mapped_column(
        Numeric(14, 2, asdecimal=True), nullable=False
    )
    date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    # Set to Active by RegisterExpense (02 §1.2), Deleted by RemoveExpense.
    record_state: Mapped[ExpenseState] = mapped_column(
        Enum(ExpenseState, name="expense_state", values_callable=enum_values),
        nullable=False,
    )
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[User] = relationship(back_populates="expenses")
    category: Mapped[Category] = relationship(back_populates="expenses")
    paymethod: Mapped[PayMethod] = relationship(back_populates="expenses")

    def __repr__(self) -> str:
        return f"<Expense id={self.id} amount_cop={self.amount_cop} date={self.date}>"