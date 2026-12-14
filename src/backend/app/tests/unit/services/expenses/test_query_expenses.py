from datetime import date
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app.services.expenses.query_expenses import QueryExpenses


@pytest.fixture
def query_dependencies():
    user_id = uuid4()
    expense_id = uuid4()

    expense = SimpleNamespace(
        id=expense_id,
        user_id=user_id,
        amount_cop=50000,
    )

    repo = Mock()
    repo.expenses.get_by_id.return_value = expense
    repo.expenses.list_by_user.return_value = [expense]
    repo.expenses.count_by_user.return_value = 1

    service = QueryExpenses(repo=repo)

    filters = SimpleNamespace(
        date_from=date(2026, 1, 1),
        date_to=date(2026, 12, 31),
        category_id=None,
        paymethod_id=None,
        record_state="Active",
    )

    return {
        "service": service,
        "repo": repo,
        "user_id": user_id,
        "expense_id": expense_id,
        "expense": expense,
        "filters": filters,
    }


def test_get_expense_success(query_dependencies):
    deps = query_dependencies

    result = deps["service"].get_expense(
        deps["expense_id"],
        deps["user_id"],
    )

    assert result is deps["expense"]
    deps["repo"].expenses.get_by_id.assert_called_once_with(
        deps["expense_id"],
        deps["user_id"],
    )


def test_get_expense_rejects_invalid_id(query_dependencies):
    deps = query_dependencies

    with pytest.raises(ValueError):
        deps["service"].get_expense(
            "invalid-id",
            deps["user_id"],
        )

    deps["repo"].expenses.get_by_id.assert_not_called()


def test_list_expenses_success(query_dependencies):
    deps = query_dependencies

    expenses, total = deps["service"].list_expenses(
        deps["user_id"],
        deps["filters"],
        limit=20,
        offset=10,
    )

    assert expenses == [deps["expense"]]
    assert total == 1

    deps["repo"].expenses.list_by_user.assert_called_once_with(
        deps["user_id"],
        deps["filters"],
        limit=20,
        offset=10,
    )

    deps["repo"].expenses.count_by_user.assert_called_once_with(
        deps["user_id"],
        deps["filters"],
    )


def test_list_expenses_rejects_invalid_pagination(query_dependencies):
    deps = query_dependencies

    with pytest.raises(ValueError):
        deps["service"].list_expenses(
            deps["user_id"],
            deps["filters"],
            limit=0,
        )

    deps["repo"].expenses.list_by_user.assert_not_called()
    deps["repo"].expenses.count_by_user.assert_not_called()


def test_list_expenses_rejects_invalid_date_range(query_dependencies):
    deps = query_dependencies
    deps["filters"].date_from = date(2026, 12, 31)
    deps["filters"].date_to = date(2026, 1, 1)

    with pytest.raises(ValueError):
        deps["service"].list_expenses(
            deps["user_id"],
            deps["filters"],
        )

    deps["repo"].expenses.list_by_user.assert_not_called()
    deps["repo"].expenses.count_by_user.assert_not_called()
