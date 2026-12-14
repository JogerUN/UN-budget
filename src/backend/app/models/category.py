"""CATEGORY — expense classification, default (copied per user) or custom.

Deliverable 02 §2.2 / §2.4 (BR-04, BR-05) and Deliverable 01 §3.2 (Category).
Categories are never physically deleted: RemoveCategory sets is_active = False.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, ForeignKey, Index, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.enums import CategoryType, enum_values

if TYPE_CHECKING:
    from app.models.category_budget import CategoryBudget
    from app.models.expense import Expense
    from app.models.user import User


class Category(Base):
    __tablename__ = "category"
    __table_args__ = (
        # BR-04: names do not repeat among the user's ACTIVE categories,
        # so the name of a deactivated category can be reused.
        Index(
            "uq_category_user_id_name_active",
            "user_id",
            "name",
            unique=True,
            postgresql_where=text("is_active"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("user.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    # BR-05: NOT NULL enum Need / Want / Saving/Debt.
    type: Mapped[CategoryType] = mapped_column(
        Enum(CategoryType, name="category_type", values_callable=enum_values),
        nullable=False,
    )
    # False for default categories copied at sign-up, True for user-created ones.
    is_custom: Mapped[bool] = mapped_column(Boolean, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )

    user: Mapped[User] = relationship(back_populates="categories")
    category_budgets: Mapped[list[CategoryBudget]] = relationship(
        back_populates="category"
    )
    expenses: Mapped[list[Expense]] = relationship(back_populates="category")

    # --- Deliverable 01 §3.2 (Category) ---
    def get_category_id(self) -> uuid.UUID:
        return self.id

    def get_name(self) -> str:
        return self.name

    def __repr__(self) -> str:
        return f"<Category id={self.id} name={self.name!r} active={self.is_active}>"