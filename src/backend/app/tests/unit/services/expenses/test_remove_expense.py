from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app.services.expenses.remove_expense import RemoveExpense


@pytest.fixture
def remove_dependencies():
    user_id = uuid4()
    expense_id = uuid4()

    expense = SimpleNamespace(
        user_id=user_id,
        record_state="Active",
    )

    repo = Mock()
    repo.expenses.get_by_id.return_value = expense
    repo.save.return_value = None

    service = RemoveExpense(
        repo=repo,
        deleted_expense_state="Deleted",
    )

    return {
        "service": service,
        "repo": repo,
        "expense": expense,
        "user_id": user_id,
        "expense_id": expense_id,
    }


def test_remove_expense_success(remove_dependencies):
    dependencies = remove_dependencies

    result = dependencies["service"].remove_expense(
        dependencies["expense_id"],
        dependencies["user_id"],
    )

    assert result.status == "Success"
    assert result.error is None
    assert dependencies["expense"].record_state == "Deleted"

    dependencies["repo"].expenses.get_by_id.assert_called_once_with(
        dependencies["expense_id"],
        dependencies["user_id"],
    )
    dependencies["repo"].save.assert_called_once_with(
        dependencies["expense"]
    )


def test_remove_expense_rejects_invalid_expense_id(remove_dependencies):
    dependencies = remove_dependencies

    result = dependencies["service"].remove_expense(
        "invalid-id",
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].expenses.get_by_id.assert_not_called()
    dependencies["repo"].save.assert_not_called()


def test_remove_expense_rejects_nonexistent_expense(remove_dependencies):
    dependencies = remove_dependencies
    dependencies["repo"].expenses.get_by_id.return_value = None

    result = dependencies["service"].remove_expense(
        dependencies["expense_id"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_remove_expense_returns_storage_error_when_lookup_fails(
    remove_dependencies,
):
    dependencies = remove_dependencies
    dependencies["repo"].expenses.get_by_id.side_effect = RuntimeError(
        "Database connection failed"
    )

    result = dependencies["service"].remove_expense(
        dependencies["expense_id"],
        dependencies["user_id"],
    )

    assert result.status == "Failed"
    assert result.error == "StorageError"

    dependencies["repo"].save.assert_not_called()


def test_remove_expense_returns_storage_error_when_save_fails(
    remove_dependencies,
):
    dependencies = remove_dependencies
    dependencies["repo"].save.side_effect = RuntimeError(
        "Database connection failed"
    )

    result = dependencies["service"].remove_expense(
        dependencies["expense_id"],
        dependencies["user_id"],
    )

    assert result.status == "Failed"
    assert result.error == "StorageError"

    assert dependencies["expense"].record_state == "Deleted"
    dependencies["repo"].save.assert_called_once()


def test_remove_expense_rejects_invalid_user_id(remove_dependencies):
    dependencies = remove_dependencies

    result = dependencies["service"].remove_expense(
        dependencies["expense_id"],
        "invalid-user-id",
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].expenses.get_by_id.assert_not_called()
    dependencies["repo"].save.assert_not_called()
