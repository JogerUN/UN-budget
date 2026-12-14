from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4
from app.repositories import StorageError


import pytest

from app.services.incomes.modify_income import ModifyIncome


@pytest.fixture
def modify_income_dependencies():
    """Create isolated mock dependencies for income modification."""

    user_id = uuid4()
    income_id = uuid4()

    income = SimpleNamespace(
        user_id=user_id,
        source="Salary",
        amount_cop=Decimal("2500000"),
        expected_date=date(2026, 12, 15),
        actual_date=None,
        record_state="Scheduled",
    )

    repo = Mock()
    repo.incomes.get_by_id.return_value = income
    repo.save.return_value = None

    service = ModifyIncome(
        repo=repo,
        scheduled_income_state="Scheduled",
        received_income_state="Received",
        deleted_income_state="Deleted",
    )

    data = SimpleNamespace(
        source="Updated salary",
        amount_cop=Decimal("2800000"),
        expected_date=date(2026, 12, 16),
        actual_date=None,
        record_state=None,
        model_fields_set={
            "source",
            "amount_cop",
            "expected_date",
        },
    )

    return {
        "service": service,
        "repo": repo,
        "income": income,
        "data": data,
        "user_id": user_id,
        "income_id": income_id,
    }


def test_modify_income_success(modify_income_dependencies):
    dependencies = modify_income_dependencies

    result = dependencies["service"].modify_income(
        dependencies["income_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Success"
    assert result.error is None

    income = dependencies["income"]

    assert income.source == "Updated salary"
    assert income.amount_cop == Decimal("2800000")
    assert income.expected_date == date(2026, 12, 16)
    assert income.actual_date is None
    assert income.record_state == "Scheduled"

    dependencies["repo"].save.assert_called_once_with(income)
    assert result.entity is income


def test_modify_income_scheduled_to_received(
    modify_income_dependencies,
):
    dependencies = modify_income_dependencies

    dependencies["data"].record_state = "Received"
    dependencies["data"].actual_date = date(2026, 12, 14)
    dependencies["data"].model_fields_set = {
        "record_state",
        "actual_date",
    }

    result = dependencies["service"].modify_income(
        dependencies["income_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Success"
    assert dependencies["income"].record_state == "Received"
    assert dependencies["income"].actual_date == date(2026, 12, 14)

    # The original expected date must be preserved.
    assert dependencies["income"].expected_date == date(2026, 12, 15)

    dependencies["repo"].save.assert_called_once()


def test_modify_income_rejects_received_without_actual_date(
    modify_income_dependencies,
):
    dependencies = modify_income_dependencies

    dependencies["data"].record_state = "Received"
    dependencies["data"].model_fields_set.add("record_state")

    result = dependencies["service"].modify_income(
        dependencies["income_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_income_rejects_received_to_scheduled(
    modify_income_dependencies,
):
    dependencies = modify_income_dependencies

    dependencies["income"].record_state = "Received"
    dependencies["income"].actual_date = date(2026, 12, 14)

    dependencies["data"].record_state = "Scheduled"
    dependencies["data"].model_fields_set.add("record_state")

    result = dependencies["service"].modify_income(
        dependencies["income_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_income_rejects_removing_received_date(
    modify_income_dependencies,
):
    dependencies = modify_income_dependencies

    dependencies["income"].record_state = "Received"
    dependencies["income"].actual_date = date(2026, 12, 14)

    dependencies["data"].actual_date = None
    dependencies["data"].model_fields_set.add("actual_date")

    result = dependencies["service"].modify_income(
        dependencies["income_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_income_rejects_actual_date_for_scheduled_income(
    modify_income_dependencies,
):
    dependencies = modify_income_dependencies

    dependencies["data"].actual_date = date(2026, 12, 14)
    dependencies["data"].model_fields_set.add("actual_date")

    result = dependencies["service"].modify_income(
        dependencies["income_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_income_rejects_nonexistent_income(
    modify_income_dependencies,
):
    dependencies = modify_income_dependencies
    dependencies["repo"].incomes.get_by_id.return_value = None

    result = dependencies["service"].modify_income(
        dependencies["income_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_income_rejects_income_from_another_user(
    modify_income_dependencies,
):
    dependencies = modify_income_dependencies
    dependencies["income"].user_id = uuid4()

    result = dependencies["service"].modify_income(
        dependencies["income_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_income_rejects_deleted_income(
    modify_income_dependencies,
):
    dependencies = modify_income_dependencies
    dependencies["income"].record_state = "Deleted"

    result = dependencies["service"].modify_income(
        dependencies["income_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_income_rejects_invalid_amount(
    modify_income_dependencies,
):
    dependencies = modify_income_dependencies

    dependencies["data"].amount_cop = Decimal("-100")
    dependencies["data"].model_fields_set.add("amount_cop")

    result = dependencies["service"].modify_income(
        dependencies["income_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_income_returns_storage_error_when_save_fails(
    modify_income_dependencies,
):
    dependencies = modify_income_dependencies
    dependencies["repo"].save.side_effect = StorageError("Database connection failed")

    result = dependencies["service"].modify_income(
        dependencies["income_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Failed"
    assert result.error == "StorageError"

    dependencies["repo"].save.assert_called_once()
