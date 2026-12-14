"""Finance Repository component (Deliverable 01, section 2.2).

Team contract: docs/contracts/repositories.md

    repo = FinancialRegistryRepository(session)
    repo.save(entity) / repo.save_all(entities)
    repo.budgets, repo.category_budgets, repo.categories,
    repo.paymethods, repo.expenses, repo.incomes
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import TypeVar

from sqlalchemy.orm import Session

from app.models.base import Base
from app.repositories.budget_repository import BudgetRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.category_budget_repository import CategoryBudgetRepository
from app.repositories.db_errors import flush_or_raise
from app.repositories.expense_repository import ExpenseRepository
from app.repositories.income_repository import IncomeRepository
from app.repositories.paymethod_repository import PayMethodRepository

T = TypeVar("T", bound=Base)


class FinancialRegistryRepository:
    """Single entry point to a user's financial data.

    Every part shares the same session, so all of them work inside the same
    transaction of the request.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self.budgets = BudgetRepository(session)
        self.categories = CategoryRepository(session)
        self.category_budgets = CategoryBudgetRepository(session)
        self.paymethods = PayMethodRepository(session)
        self.expenses = ExpenseRepository(session)
        self.incomes = IncomeRepository(session)

    def save(self, entity: T) -> T:
        """Create or update an entity: add + flush, no commit.

        It is the save(...) message of diagrams 1.1 and 1.2 (Deliverable 02).

        Rules:
            - Contract rule 1: flush only; get_db commits or rolls back.
            - Contract rule 3: raises DuplicateError, ConstraintViolationError,
              ReferenceNotFoundError or StorageError.
            - Contract rule 4 / REQ-11: soft deletes are state changes saved here
              (Expense/Income record_state = "Deleted", Category/PayMethod
              is_active = False). Nothing financial is physically deleted.
            - created_at / updated_at are set by the database (Deliverable 02 §1.2).
        """
        self._session.add(entity)
        flush_or_raise(self._session, type(entity).__name__)
        return entity

    def save_all(self, entities: Sequence[T]) -> list[T]:
        """Save several entities in a single flush.

        E.g. save_all([budget, *category_budgets]) in diagram 1.1, step 6.

        Rules:
            - BR-01: a budget is stored together with its allocations. A flush
              failure rolls back the whole transaction, so neither the budget
              nor the other allocations remain saved.
            - Contract rules 1 and 3: same as save().
        """
        items = list(entities)
        self._session.add_all(items)
        flush_or_raise(self._session, type(items[0]).__name__ if items else "Entity")
        return items
