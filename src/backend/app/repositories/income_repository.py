"""repo.incomes — money the user received or expects to receive (REQ-03, BR-03).

Team contract: docs/contracts/repositories.md, section ``repo.incomes``.
Used by RegisterIncome, ProgramIncome, ModifyIncome, RemoveIncome and BalanceManager.
Not instantiated directly: use it as ``FinancialRegistryRepository(session).incomes``.

An income is Scheduled (ProgramIncome: expected_date only) or Received
(RegisterIncome: actual_date too). No delete (contract rule 4): RemoveIncome sets
record_state = Deleted and calls repo.save(income); the row stays (REQ-11).
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session

from app.models import Income, IncomeState
from app.repositories.contracts import IncomeFilters
from app.repositories.db_errors import storage_errors

# The date that best represents an income: when it arrived if it was received,
# when it is expected otherwise. Used to filter and order lists (team decision).
_EFFECTIVE_DATE = func.coalesce(Income.actual_date, Income.expected_date)

# What "not deleted" means for incomes (contract rule 6).
_VISIBLE_STATES = (IncomeState.SCHEDULED, IncomeState.RECEIVED)


class IncomeRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, income_id: UUID, user_id: UUID) -> Income | None:
        """Return the user's income, Scheduled or Received, or None.

        Rules:
            - Need-01 / contract rule 5: filtered by user_id.
            - Contract rule 2: None when it does not exist, belongs to another
              user or was deleted, so ModifyIncome and RemoveIncome cannot act
              on a deleted income.
            - BR-03: both states are returned; ModifyIncome can turn a Scheduled
              income into Received when the money arrives (it must also set
              actual_date, or save raises ConstraintViolationError).
        """
        stmt = select(Income).where(
            Income.id == income_id,
            Income.user_id == user_id,
            Income.record_state.in_(_VISIBLE_STATES),
        )
        with storage_errors("Income"):
            return self._session.scalars(stmt).one_or_none()

    def list_by_user(
        self, user_id: UUID, filters: IncomeFilters, *, limit: int = 50, offset: int = 0
    ) -> list[Income]:
        """Return one page of the user's incomes, newest effective date first.

        Effective date = actual_date if received, else expected_date. date_from
        and date_to filter by it as well.

        Rules:
            - Contract rule 6: record_state=None (the default) returns Scheduled
              and Received, never Deleted; Deleted ones only if asked for.
            - BR-03: scheduled and received incomes are listed together, each on
              the date that represents it.
            - Need-01 / contract rule 5: filtered by user_id.
            - created_at and id break ties so every page is stable between calls.
        """
        stmt = (
            select(Income)
            .where(*_filter_conditions(user_id, filters))
            .order_by(_EFFECTIVE_DATE.desc(), Income.created_at.desc(), Income.id.desc())
            .limit(limit)
            .offset(offset)
        )
        with storage_errors("Income"):
            return list(self._session.scalars(stmt))

    def count_by_user(self, user_id: UUID, filters: IncomeFilters) -> int:
        """Return how many incomes match the filters (the total behind list_by_user's pages).

        Rules:
            - Same conditions as list_by_user (shared helper), so the total and
              the pages always agree.
            - Contract rule 6 and Need-01 / rule 5, as in list_by_user.
        """
        stmt = select(func.count()).select_from(Income).where(
            *_filter_conditions(user_id, filters)
        )
        with storage_errors("Income"):
            return self._session.scalar(stmt) or 0

    def sum_received(self, user_id: UUID, date_from: date, date_to: date) -> Decimal:
        """Return the money actually received between two dates (both included), by actual_date.

        For BalanceManager: real income to compare with real expenses (ADR-0006).

        Rules:
            - Contract rule 6: only Received incomes count.
            - BR-03: a Received income always has actual_date (database CHECK),
              so none is left out of the sum for lack of a date.
            - BR-06: exact COP Decimal; Decimal("0") when there are none.
            - Need-01 / contract rule 5: filtered by user_id.
        """
        stmt = select(func.sum(Income.amount_cop)).where(
            Income.user_id == user_id,
            Income.record_state == IncomeState.RECEIVED,
            Income.actual_date.between(date_from, date_to),
        )
        with storage_errors("Income"):
            total = self._session.scalar(stmt)
        return total if total is not None else Decimal("0")

    def sum_scheduled(self, user_id: UUID, date_from: date, date_to: date) -> Decimal:
        """Return the money still expected between two dates (both included), by expected_date.

        For BalanceManager: income planned but not received yet.

        Rules:
            - Contract rule 6: only Scheduled incomes count; once received, an
              income moves to sum_received, so it is never counted twice.
            - BR-03: a scheduled income has no actual_date yet, so it is placed
              by expected_date.
            - BR-06: exact COP Decimal; Decimal("0") when there are none.
            - Need-01 / contract rule 5: filtered by user_id.
        """
        stmt = select(func.sum(Income.amount_cop)).where(
            Income.user_id == user_id,
            Income.record_state == IncomeState.SCHEDULED,
            Income.expected_date.between(date_from, date_to),
        )
        with storage_errors("Income"):
            total = self._session.scalar(stmt)
        return total if total is not None else Decimal("0")


def _filter_conditions(user_id: UUID, filters: IncomeFilters) -> list[ColumnElement[bool]]:
    """WHERE conditions shared by list_by_user and count_by_user.

    user_id and the state always apply; the dates only when they are set.
    """
    conditions = [Income.user_id == user_id]
    if filters.record_state is None:
        conditions.append(Income.record_state.in_(_VISIBLE_STATES))
    else:
        conditions.append(Income.record_state == filters.record_state)
    if filters.date_from is not None:
        conditions.append(_EFFECTIVE_DATE >= filters.date_from)
    if filters.date_to is not None:
        conditions.append(_EFFECTIVE_DATE <= filters.date_to)
    return conditions
