from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4
from app.repositories import StorageError

import pytest

from app.services.incomes.remove_income import RemoveIncome


@pytest.fixture
def remove_income_dependencies():
    user_id = uuid4()
    income_id = uuid4()

    income = SimpleNamespace(
        user_id=user_id,
        record_state="Scheduled",
    )

    repo = Mock()
    repo.incomes.get_by_id.return_value = income
    repo.save.return_value = None

    service = RemoveIncome(
        repo=repo,
        deleted_income_state="Deleted",
    )

    return {
        "service": service,
        "repo": repo,
        "income": income,
        "user_id": user_id,
        "income_id": income_id,
    }


def test_remove_income_success(remove_income_dependencies):
    dependencies = remove_income_dependencies

    result = dependencies["service"].remove_income(
        dependencies["income_id"],
        dependencies["user_id"],
    )

    assert result.status == "Success"
    assert result.error is None
    assert dependencies["income"].record_state == "Deleted"

    dependencies["repo"].incomes.get_by_id.assert_called_once_with(
        dependencies["income_id"],
        dependencies["user_id"],
    )
    dependencies["repo"].save.assert_called_once_with(
        dependencies["income"]
    )


def test_remove_income_rejects_invalid_income_id(
    remove_income_dependencies,
):
    dependencies = remove_income_dependencies

    result = dependencies["service"].remove_income(
        "invalid-id",
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].incomes.get_by_id.assert_not_called()
    dependencies["repo"].save.assert_not_called()


def test_remove_income_rejects_nonexistent_income(
    remove_income_dependencies,
):
    dependencies = remove_income_dependencies
    dependencies["repo"].incomes.get_by_id.return_value = None

    result = dependencies["service"].remove_income(
        dependencies["income_id"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_remove_income_returns_storage_error_when_lookup_fails(
    remove_income_dependencies,
):
    dependencies = remove_income_dependencies
    dependencies["repo"].incomes.get_by_id.side_effect = StorageError(
        "Database connection failed"
    )

    result = dependencies["service"].remove_income(
        dependencies["income_id"],
        dependencies["user_id"],
    )

    assert result.status == "Failed"
    assert result.error == "StorageError"

    dependencies["repo"].save.assert_not_called()


def test_remove_income_returns_storage_error_when_save_fails(
    remove_income_dependencies,
):
    dependencies = remove_income_dependencies
    dependencies["repo"].save.side_effect = StorageError(
        "Database connection failed"
    )

    result = dependencies["service"].remove_income(
        dependencies["income_id"],
        dependencies["user_id"],
    )

    assert result.status == "Failed"
    assert result.error == "StorageError"

    assert dependencies["income"].record_state == "Deleted"
    dependencies["repo"].save.assert_called_once()


def test_remove_income_rejects_invalid_user_id(
    remove_income_dependencies,
):
    dependencies = remove_income_dependencies

    result = dependencies["service"].remove_income(
        dependencies["income_id"],
        "invalid-user-id",
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].incomes.get_by_id.assert_not_called()
    dependencies["repo"].save.assert_not_called()
