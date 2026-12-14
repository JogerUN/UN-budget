"""INCOME — money received or expected to be received (REQ-03, BR-03).

Deliverable 02 §2.2 / §2.4 and Deliverable 01 §3.2 (Income).
- ProgramIncome stores Scheduled + expected_date; RegisterIncome stores
  Received + actual_date.
- Soft delete only: record_state = Deleted (REQ-11).
- created_at / updated_at are assigned by the database.
"""
from __future__ import annotations

import uuid
import datetime as dt
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, Date, DateTime, Enum, ForeignKey, Numeric, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import IncomeState, enum_values

if TYPE_CHECKING:
    from app.models.user import User


class Income(Base):
    __tablename__ = "income"
    __table_args__ = (
        CheckConstraint("amount_cop > 0", name="amount_cop_positive"),
        # BR-03: a received income must have its actual date.
        CheckConstraint(
            "record_state <> 'Received' OR actual_date IS NOT NULL",
            name="received_has_actual_date",
        ),
    )
    # Bring created_at/updated_at back in the same INSERT or UPDATE (RETURNING).
    # The default ("auto") only does it on INSERT; after ModifyIncome or
    # RemoveIncome, updated_at would need another query with the session open.
    __mapper_args__ = {"eager_defaults": True}

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("user.id"), nullable=False
    )
    source: Mapped[str] = mapped_column(String, nullable=False)
    amount_cop: Mapped[Decimal] = mapped_column(
        Numeric(14, 2, asdecimal=True), nullable=False
    )
    expected_date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    actual_date: Mapped[Optional[dt.date]] = mapped_column(Date, nullable=True)
    record_state: Mapped[IncomeState] = mapped_column(
        Enum(IncomeState, name="income_state", values_callable=enum_values),
        nullable=False,
    )
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[User] = relationship(back_populates="incomes")

    def __repr__(self) -> str:
        return f"<Income id={self.id} amount_cop={self.amount_cop} state={self.record_state}>"