from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app.services.expenses.register_expense import RegisterExpense


@pytest.fixture
def expense_dependencies():
    """Create isolated mock dependencies for expense registration."""

    user_id = uuid4()
    category_id = uuid4()
    paymethod_id = uuid4()

    category = SimpleNamespace(
        user_id=user_id,
        is_active=True,
    )

    paymethod = SimpleNamespace(
        user_id=user_id,
        is_active=True,
    )

    repo = Mock()
    repo.categories.get_by_id.return_value = category
    repo.paymethods.get_by_id.return_value = paymethod
    repo.save.return_value = None

    balance_manager = Mock()
    balance_manager.verify_category_limit.return_value = SimpleNamespace(
        is_overrun=False
    )

    expense_model = Mock()
    active_expense_state = "Active"

    service = RegisterExpense(
        repo=repo,
        balance_manager=balance_manager,
        expense_model=expense_model,
        active_expense_state=active_expense_state,
    )

    data = SimpleNamespace(
        category_id=category_id,
        paymethod_id=paymethod_id,
        amount_cop=Decimal("50000"),
        date=date(2026, 12, 13),
    )

    return {
        "service": service,
        "repo": repo,
        "balance_manager": balance_manager,
        "expense_model": expense_model,
        "data": data,
        "user_id": user_id,
        "category": category,
        "paymethod": paymethod,
        "category_id": category_id,
        "paymethod_id": paymethod_id,
    }

def test_register_expense_success(expense_dependencies):
    dependencies = expense_dependencies

    result = dependencies["service"].register_expense(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Success"
    assert result.error is None
    assert result.alert is None

    dependencies["repo"].save.assert_called_once()
    dependencies["balance_manager"].verify_category_limit.assert_called_once_with(
        dependencies["user_id"],
        dependencies["category_id"],
        Decimal("50000"),
        dependencies["data"].date,
    )

@pytest.mark.parametrize(
    "invalid_amount",
    [
        Decimal("0"),
        Decimal("-100"),
    ],
)
def test_register_expense_rejects_invalid_amount(
    expense_dependencies,
    invalid_amount,
):
    dependencies = expense_dependencies
    dependencies["data"].amount_cop = invalid_amount

    result = dependencies["service"].register_expense(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()
    dependencies["balance_manager"].verify_category_limit.assert_not_called()

def test_register_expense_rejects_nonexistent_category(expense_dependencies):
    dependencies = expense_dependencies
    dependencies["repo"].categories.get_by_id.return_value = None

    result = dependencies["service"].register_expense(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()
    dependencies["balance_manager"].verify_category_limit.assert_not_called()


def test_register_expense_rejects_inactive_category(expense_dependencies):
    dependencies = expense_dependencies
    dependencies["category"].is_active = False

    result = dependencies["service"].register_expense(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()
    dependencies["balance_manager"].verify_category_limit.assert_not_called()


def test_register_expense_rejects_nonexistent_paymethod(expense_dependencies):
    dependencies = expense_dependencies
    dependencies["repo"].paymethods.get_by_id.return_value = None

    result = dependencies["service"].register_expense(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()
    dependencies["balance_manager"].verify_category_limit.assert_not_called()


def test_register_expense_rejects_inactive_paymethod(expense_dependencies):
    dependencies = expense_dependencies
    dependencies["paymethod"].is_active = False

    result = dependencies["service"].register_expense(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()
    dependencies["balance_manager"].verify_category_limit.assert_not_called()


def test_register_expense_rejects_category_from_another_user(
    expense_dependencies,
):
    dependencies = expense_dependencies
    dependencies["category"].user_id = uuid4()

    result = dependencies["service"].register_expense(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()

def test_register_expense_rejects_paymethod_from_another_user(
    expense_dependencies,
):
    dependencies = expense_dependencies
    dependencies["paymethod"].user_id = uuid4()

    result = dependencies["service"].register_expense(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()

def test_register_expense_returns_storage_error_when_save_fails(
    expense_dependencies,
):
    dependencies = expense_dependencies
    dependencies["repo"].save.side_effect = RuntimeError(
        "Database connection failed"
    )

    result = dependencies["service"].register_expense(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Failed"
    assert result.error == "StorageError"

    dependencies["repo"].save.assert_called_once()
    dependencies["balance_manager"].verify_category_limit.assert_not_called()

def test_register_expense_returns_overrun_alert(expense_dependencies):
    dependencies = expense_dependencies

    dependencies["balance_manager"].verify_category_limit.return_value = (
        SimpleNamespace(is_overrun=True)
    )

    result = dependencies["service"].register_expense(
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Success"
    assert result.error is None
    assert result.alert == "Overrun"

    dependencies["repo"].save.assert_called_once()
    dependencies["balance_manager"].verify_category_limit.assert_called_once_with(
        dependencies["user_id"],
        dependencies["category_id"],
        Decimal("50000"),
        dependencies["data"].date,
    )

