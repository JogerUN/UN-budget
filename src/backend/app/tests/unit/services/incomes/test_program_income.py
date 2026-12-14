from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4
from app.repositories import StorageError

import pytest

from app.services.incomes.program_income import ProgramIncome


@pytest.fixture
def program_income_dependencies():
    user_id = uuid4()

    data = SimpleNamespace(
        source="Freelance",
        amount_cop=Decimal("800000"),
        expected_date=date(2026, 12, 20),
        actual_date=None,
    )

    income = SimpleNamespace()

    repo = Mock()
    income_model = Mock(return_value=income)

    service = ProgramIncome(
        repo=repo,
        income_model=income_model,
        scheduled_income_state="Scheduled",
    )

    return {
        "service": service,
        "repo": repo,
        "income_model": income_model,
        "data": data,
        "income": income,
        "user_id": user_id,
    }


def test_program_income_success(program_income_dependencies):
    dependencies = program_income_dependencies

    result = dependencies["service"].program_income(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Success"
    assert result.error is None

    dependencies["income_model"].assert_called_once_with(
        user_id=dependencies["user_id"],
        source="Freelance",
        amount_cop=Decimal("800000"),
        expected_date=date(2026, 12, 20),
        actual_date=None,
        record_state="Scheduled",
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
def test_program_income_rejects_invalid_amount(
    program_income_dependencies,
    invalid_amount,
):
    dependencies = program_income_dependencies
    dependencies["data"].amount_cop = invalid_amount

    result = dependencies["service"].program_income(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["income_model"].assert_not_called()
    dependencies["repo"].save.assert_not_called()


def test_program_income_rejects_actual_date(
    program_income_dependencies,
):
    dependencies = program_income_dependencies
    dependencies["data"].actual_date = date(2026, 12, 19)

    result = dependencies["service"].program_income(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["income_model"].assert_not_called()
    dependencies["repo"].save.assert_not_called()


def test_program_income_rejects_invalid_user_id(
    program_income_dependencies,
):
    dependencies = program_income_dependencies

    result = dependencies["service"].program_income(
        dependencies["data"],
        "invalid-user",
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["income_model"].assert_not_called()


def test_program_income_returns_storage_error_when_save_fails(
    program_income_dependencies,
):
    dependencies = program_income_dependencies
    dependencies["repo"].save.side_effect = StorageError("Database connection failed")

    result = dependencies["service"].program_income(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Failed"
    assert result.error == "StorageError"

    dependencies["repo"].save.assert_called_once_with(
        dependencies["income"]
    )
