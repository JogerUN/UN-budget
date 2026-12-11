"""repo.categories — each user's expense categories (REQ-01, BR-04, BR-05).

Team contract: docs/contracts/repositories.md, section ``repo.categories``.
Used by BudgetRegister, AddCategory, ModifyCategory and RemoveCategory.
Not instantiated directly: use it as ``FinancialRegistryRepository(session).categories``.

No delete (contract rule 4): RemoveCategory sets is_active = False and calls repo.save(category).
"""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Category, CategoryType
from app.repositories.db_errors import storage_errors


class CategoryRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, category_id: UUID, user_id: UUID) -> Category | None:
        """Return the user's category, active or not, or None.

        Rules:
            - Need-01 / contract rule 5: filtered by user_id.
            - Contract rule 2: None when not found.
            - Includes inactive categories: they are never physically deleted, and
              old expenses and budgets keep showing them (Deliverable 01 §3.3,
              RemoveCategory). Rejecting an inactive one is the caller's decision
              (e.g. RegisterExpense, Deliverable 01 §3.4 step 3).
        """
        stmt = select(Category).where(Category.id == category_id, Category.user_id == user_id)
        with storage_errors("Category"):
            return self._session.scalars(stmt).one_or_none()

    def get_by_name(self, user_id: UUID, name: str) -> Category | None:
        """Return the user's ACTIVE category with exactly that name, or None.

        Used by AddCategory to validate a custom category name (REQ-01, alternative flow).

        Rules:
            - BR-04: names do not repeat among the user's active categories. Same
              criteria as the partial index UNIQUE (user_id, name) WHERE is_active,
              so there is never more than one match; a concurrent duplicate raises
              DuplicateError on save.
            - Exact, case-sensitive match, like the index. Normalizing the name
              (e.g. strip) is AddCategory's job, before this call and before save.
            - Need-01 / contract rule 5: filtered by user_id.
        """
        stmt = select(Category).where(
            Category.user_id == user_id,
            Category.name == name,
            Category.is_active,
        )
        with storage_errors("Category"):
            return self._session.scalars(stmt).one_or_none()

    def list_by_user(
        self,
        user_id: UUID,
        *,
        category_type: CategoryType | None = None,
        only_active: bool = True,
    ) -> list[Category]:
        """Return the user's categories ordered by name.

        Backs BudgetRegister.get_categories(user_id): the categories offered when
        building a budget (REQ-01 main flow, step 3).

        Rules:
            - BR-05: every category is Need, Want or Saving/Debt; category_type
              filters by one of them.
            - BR-04: default categories are copied to each user at sign-up
              (is_custom = False) next to the user's custom ones, so both come
              from this query.
            - Deliverable 01 §3.3: inactive categories are hidden from future
              budgets and expenses (only_active=True by default).
            - Need-01 / contract rule 5: filtered by user_id.
        """
        stmt = select(Category).where(Category.user_id == user_id)
        if category_type is not None:
            stmt = stmt.where(Category.type == category_type)
        if only_active:
            stmt = stmt.where(Category.is_active)
        stmt = stmt.order_by(Category.name, Category.id)
        with storage_errors("Category"):
            return list(self._session.scalars(stmt))
