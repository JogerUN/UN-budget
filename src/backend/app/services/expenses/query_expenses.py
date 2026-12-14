from datetime import date, datetime
from typing import Any, Protocol
from uuid import UUID


class ExpenseFiltersInput(Protocol):
    """Filters accepted by the expense repository."""

    date_from: date | None
    date_to: date | None
    category_id: UUID | None
    paymethod_id: UUID | None
    record_state: Any


class QueryExpenses:
    """
    Business logic for querying expenses.

    Supports individual expense lookup and filtered, paginated listings.
    The repository is responsible for database access and user isolation.
    """

    def __init__(self, repo: Any) -> None:
        self.repo = repo

    def get_expense(
        self,
        expense_id: UUID,
        user_id: UUID,
    ) -> Any | None:
        """
        Return an active expense belonging to the authenticated user.

        Returns None when the expense does not exist, belongs to another
        user or has been logically deleted.
        """

        if not isinstance(expense_id, UUID):
            raise ValueError("expense_id must be a UUID")

        if not isinstance(user_id, UUID):
            raise ValueError("user_id must be a UUID")

        return self.repo.expenses.get_by_id(expense_id, user_id)

    def list_expenses(
        self,
        user_id: UUID,
        filters: ExpenseFiltersInput,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[Any], int]:
        """
        Return a filtered page of expenses and the matching total count.

        The repository applies the filters, user isolation and ordering.
        """

        if not isinstance(user_id, UUID):
            raise ValueError("user_id must be a UUID")

        if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
            raise ValueError("limit must be a positive integer")

        if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0:
            raise ValueError("offset must be a non-negative integer")

        date_from = getattr(filters, "date_from", None)
        date_to = getattr(filters, "date_to", None)
        category_id = getattr(filters, "category_id", None)
        paymethod_id = getattr(filters, "paymethod_id", None)

        if (
            date_from is not None
            and (
                not isinstance(date_from, date)
                or isinstance(date_from, datetime)
            )
        ):
            raise ValueError("date_from must be a date")

        if (
            date_to is not None
            and (
                not isinstance(date_to, date)
                or isinstance(date_to, datetime)
            )
        ):
            raise ValueError("date_to must be a date")

        if date_from is not None and date_to is not None:
            if date_from > date_to:
                raise ValueError("date_from cannot be later than date_to")

        if category_id is not None and not isinstance(category_id, UUID):
            raise ValueError("category_id must be a UUID")

        if paymethod_id is not None and not isinstance(paymethod_id, UUID):
            raise ValueError("paymethod_id must be a UUID")

        expenses = self.repo.expenses.list_by_user(
            user_id,
            filters,
            limit=limit,
            offset=offset,
        )

        total = self.repo.expenses.count_by_user(
            user_id,
            filters,
        )

        return expenses, total
