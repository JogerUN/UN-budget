"""USER — end user profile and authentication data (Deliverable 02 §2.2)."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.budget import Budget
    from app.models.category import Category
    from app.models.expense import Expense
    from app.models.income import Income
    from app.models.paymethod import PayMethod


class User(Base):
    # "user" is a reserved word in PostgreSQL; SQLAlchemy quotes it automatically.
    __tablename__ = "user"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    first_name: Mapped[str] = mapped_column(String, nullable=False)
    last_name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    # Only the hash is stored, never the plain password (02 §2.4).
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    registration_date: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now()
    )

    budgets: Mapped[list[Budget]] = relationship(back_populates="user")
    categories: Mapped[list[Category]] = relationship(back_populates="user")
    paymethods: Mapped[list[PayMethod]] = relationship(back_populates="user")
    expenses: Mapped[list[Expense]] = relationship(back_populates="user")
    incomes: Mapped[list[Income]] = relationship(back_populates="user")

    @validates("email")
    def _normalize_email(self, key: str, email: str | None) -> str | None:
        """Store every email in lowercase, whoever assigns it.

        UNIQUE (email) is case-sensitive in PostgreSQL, while UserRepository
        compares emails in lowercase (contracts.py). Normalizing here keeps both
        in agreement: "Ana@Mail.com" and "ana@mail.com" become the same account,
        so the second one raises DuplicateError(field="email") (02 §2.4: accounts
        are unique) and get_by_email never finds two rows.
        None is left as is: NOT NULL rejects it on flush.
        """
        return email.lower() if email is not None else email

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"