"""PAYMETHOD — source of money (Deliverable 02 §2.2).

Payment methods are never physically deleted: they are deactivated with
is_active = False, so past expenses keep their paymethod_id (02 §2.4, REQ-11).
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, ForeignKey, String, UniqueConstraint, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import PayMethodType, enum_values

if TYPE_CHECKING:
    from app.models.expense import Expense
    from app.models.user import User


class PayMethod(Base):
    __tablename__ = "paymethod"
    __table_args__ = (UniqueConstraint("user_id", "name"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("user.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    type: Mapped[PayMethodType] = mapped_column(
        Enum(PayMethodType, name="paymethod_type", values_callable=enum_values),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )

    user: Mapped[User] = relationship(back_populates="paymethods")
    expenses: Mapped[list[Expense]] = relationship(back_populates="paymethod")

    def __repr__(self) -> str:
        return f"<PayMethod id={self.id} name={self.name!r} active={self.is_active}>"