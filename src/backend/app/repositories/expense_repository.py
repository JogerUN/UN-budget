"""repo.expenses — money the user spent (REQ-02).

Team contract: docs/contracts/repositories.md, section ``repo.expenses``.
Used by RegisterExpense, ModifyExpense, RemoveExpense and BalanceManager.
Not instantiated directly: use it as ``FinancialRegistryRepository(session).expenses``.

No delete (contract rule 4): RemoveExpense sets record_state = Deleted and calls
repo.save(expense); the row stays for the history (REQ-11).
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Category, Expense, ExpenseState
from app.repositories.contracts import CategoryTotal, ExpenseFilters
from app.repositories.db_errors import storage_errors


class ExpenseRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, expense_id: UUID, user_id: UUID) -> Expense | None:
        """Return the user's active expense, or None.

        Loads its Category (the expense type is category.type, BR-05) and its PayMethod.

        Rules:
            - Need-01 / contract rule 5: filtered by user_id.
            - Contract rule 2: None when it does not exist, belongs to another
              user or was deleted, so ModifyExpense and RemoveExpense cannot act
              on a deleted expense.
            - REQ-11: deleted expenses stay in the table with record_state =
              Deleted; this method just does not return them.
        """
        stmt = (
            select(Expense)
            .where(
                Expense.id == expense_id,
                Expense.user_id == user_id,
                Expense.record_state == ExpenseState.ACTIVE,
            )
            .options(*_with_category_and_paymethod())
        )
        with storage_errors("Expense"):
            return self._session.scalars(stmt).one_or_none()

    def list_by_user(
        self, user_id: UUID, filters: ExpenseFilters, *, limit: int = 50, offset: int = 0
    ) -> list[Expense]:
        """Return one page of the user's expenses, newest first.

        Each expense comes with its Category and PayMethod loaded, which is what
        an expense list shows (REQ-02: category, type and payment method).

        Rules:
            - Contract rule 6: only Active expenses by default
              (ExpenseFilters.record_state); Deleted ones only if asked for.
            - Need-01 / contract rule 5: filtered by user_id.
            - Date descending; created_at and id break ties so every page is
              stable between calls (limit/offset paging).
        """
        stmt = (
            select(Expense)
            .where(*_filter_conditions(user_id, filters))
            .options(*_with_category_and_paymethod())
            .order_by(Expense.date.desc(), Expense.created_at.desc(), Expense.id.desc())
            .limit(limit)
            .offset(offset)
        )
        with storage_errors("Expense"):
            return list(self._session.scalars(stmt))

    def count_by_user(self, user_id: UUID, filters: ExpenseFilters) -> int:
        """Return how many expenses match the filters (the total behind list_by_user's pages).

        Rules:
            - Same conditions as list_by_user (shared helper), so the total and
              the pages always agree.
            - Contract rule 6 and Need-01 / rule 5, as in list_by_user.
        """
        stmt = select(func.count()).select_from(Expense).where(
            *_filter_conditions(user_id, filters)
        )
        with storage_errors("Expense"):
            return self._session.scalar(stmt) or 0

    def sum_for_category(
        self, user_id: UUID, category_id: UUID, date_from: date, date_to: date
    ) -> Decimal:
        """Return what the user spent in one category between two dates (both included).

        Used by BalanceManager.verify_category_limit (diagram 1.2): the expense
        date picks the budget month, and the caller passes that month's first
        and last day.

        Rules:
            - BR-02: runs after save, so the total already includes the expense
              just registered (save flushed it into the same transaction); the
              caller must not add amount_cop again (Deliverable 02, section 1.2).
            - Contract rule 6: only Active expenses count.
            - BR-06: COP, summed exactly as NUMERIC(14, 2) and returned as Decimal;
              Decimal("0") when there are no expenses.
            - Need-01 / contract rule 5: filtered by user_id.
        """
        stmt = select(func.sum(Expense.amount_cop)).where(
            Expense.user_id == user_id,
            Expense.category_id == category_id,
            Expense.record_state == ExpenseState.ACTIVE,
            Expense.date.between(date_from, date_to),
        )
        with storage_errors("Expense"):
            total = self._session.scalar(stmt)
        return total if total is not None else Decimal("0")

    def sum_by_category(
        self, user_id: UUID, date_from: date, date_to: date
    ) -> list[CategoryTotal]:
        """Return the user's spending per category between two dates, ordered by category name.

        For BalanceManager and the dashboard (ADR-0006: totals are computed on
        the server, never in the browser). Only categories with active expenses
        in the period appear.

        Rules:
            - BR-05: each total carries its category type (Need, Want, Saving/Debt).
            - Contract rule 6: only Active expenses count.
            - BR-06: totals are exact COP Decimals.
            - Need-01 / contract rule 5: filtered by user_id.
        """
        stmt = (
            select(
                Category.id.label("category_id"),
                Category.name.label("category_name"),
                Category.type.label("category_type"),
                func.sum(Expense.amount_cop).label("total_amount_cop"),
            )
            .select_from(Expense)
            .join(Expense.category)
            .where(
                Expense.user_id == user_id,
                Expense.record_state == ExpenseState.ACTIVE,
                Expense.date.between(date_from, date_to),
            )
            .group_by(Category.id, Category.name, Category.type)
            .order_by(Category.name, Category.id)
        )
        with storage_errors("Expense"):
            rows = self._session.execute(stmt).all()
        return [
            CategoryTotal(
                category_id=row.category_id,
                category_name=row.category_name,
                category_type=row.category_type,
                total_amount_cop=row.total_amount_cop,
            )
            for row in rows
        ]


def _filter_conditions(user_id: UUID, filters: ExpenseFilters) -> list[ColumnElement[bool]]:
    """WHERE conditions shared by list_by_user and count_by_user.

    user_id and record_state always apply; every other filter only when it is set.
    """
    conditions = [Expense.user_id == user_id, Expense.record_state == filters.record_state]
    if filters.date_from is not None:
        conditions.append(Expense.date >= filters.date_from)
    if filters.date_to is not None:
        conditions.append(Expense.date <= filters.date_to)
    if filters.category_id is not None:
        conditions.append(Expense.category_id == filters.category_id)
    if filters.paymethod_id is not None:
        conditions.append(Expense.paymethod_id == filters.paymethod_id)
    return conditions


def _with_category_and_paymethod():
    """Loader options: the expense's Category and PayMethod in the same SELECT (JOIN)."""
    return (
        joinedload(Expense.category, innerjoin=True),
        joinedload(Expense.paymethod, innerjoin=True),
    )
