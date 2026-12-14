from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from app.repositories import StorageError
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app.services.incomes.register_income import RegisterIncome


@pytest.fixture
def register_income_dependencies():
    user_id = uuid4()

    data = SimpleNamespace(
        source="Salary",
        amount_cop=Decimal("2500000"),
        expected_date=date(2026, 12, 15),
        actual_date=date(2026, 12, 14),
    )

    income = SimpleNamespace()

    repo = Mock()
    income_model = Mock(return_value=income)

    service = RegisterIncome(
        repo=repo,
        income_model=income_model,
        received_income_state="Received",
    )

    return {
        "service": service,
        "repo": repo,
        "income_model": income_model,
        "data": data,
        "income": income,
        "user_id": user_id,
    }


def test_register_income_success(register_income_dependencies):
    dependencies = register_income_dependencies

    result = dependencies["service"].register_income(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Success"
    assert result.error is None

    dependencies["income_model"].assert_called_once_with(
        user_id=dependencies["user_id"],
        source="Salary",
        amount_cop=Decimal("2500000"),
        expected_date=date(2026, 12, 15),
        actual_date=date(2026, 12, 14),
        record_state="Received",
    )

    dependencies["repo"].save.assert_called_once_with(
        dependencies["income"]
    )
    assert result.entity is dependencies["income"]


@pytest.mark.parametrize(
    "invalid_amount",
    [
        Decimal("0"),
        Decimal("-100"),
        Decimal("NaN"),
        Decimal("Infinity"),
    ],
)
def test_register_income_rejects_invalid_amount(
    register_income_dependencies,
    invalid_amount,
):
    dependencies = register_income_dependencies
    dependencies["data"].amount_cop = invalid_amount

    result = dependencies["service"].register_income(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["income_model"].assert_not_called()
    dependencies["repo"].save.assert_not_called()


def test_register_income_rejects_missing_actual_date(
    register_income_dependencies,
):
    dependencies = register_income_dependencies
    dependencies["data"].actual_date = None

    result = dependencies["service"].register_income(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["income_model"].assert_not_called()
    dependencies["repo"].save.assert_not_called()


def test_register_income_rejects_invalid_user_id(
    register_income_dependencies,
):
    dependencies = register_income_dependencies

    result = dependencies["service"].register_income(
        dependencies["data"],
        "invalid-user",
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["income_model"].assert_not_called()


def test_register_income_returns_storage_error_when_save_fails(
    register_income_dependencies,
):
    dependencies = register_income_dependencies
    dependencies["repo"].save.side_effect = StorageError("Database connection failed")

    result = dependencies["service"].register_income(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Failed"
    assert result.error == "StorageError"

    dependencies["repo"].save.assert_called_once_with(
        dependencies["income"]
    )
