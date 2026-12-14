from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from app.services.expenses.modify_expense import ModifyExpense


@pytest.fixture
def modify_dependencies():
    """Create isolated mock dependencies for expense modification."""

    user_id = uuid4()
    expense_id = uuid4()
    category_id = uuid4()
    paymethod_id = uuid4()

    expense = SimpleNamespace(
        user_id=user_id,
        category_id=uuid4(),
        paymethod_id=uuid4(),
        amount_cop=Decimal("30000"),
        date=date(2026, 12, 10),
        record_state="Active",
    )

    category = SimpleNamespace(
        user_id=user_id,
        is_active=True,
    )

    paymethod = SimpleNamespace(
        user_id=user_id,
        is_active=True,
    )

    repo = Mock()
    repo.expenses.get_by_id.return_value = expense
    repo.categories.get_by_id.return_value = category
    repo.paymethods.get_by_id.return_value = paymethod
    repo.save.return_value = None

    balance_manager = Mock()
    balance_manager.verify_category_limit.return_value = (
        SimpleNamespace(is_overrun=False)
    )

    active_expense_state = "Active"

    service = ModifyExpense(
        repo=repo,
        balance_manager=balance_manager,
        active_expense_state=active_expense_state,
    )

    data = SimpleNamespace(
    category_id=category_id,
    paymethod_id=paymethod_id,
    amount_cop=Decimal("50000"),
    date=date(2026, 12, 13),
    model_fields_set={
        "category_id",
        "paymethod_id",
        "amount_cop",
        "date",
        },
    )

    return {
        "service": service,
        "repo": repo,
        "balance_manager": balance_manager,
        "expense": expense,
        "category": category,
        "paymethod": paymethod,
        "data": data,
        "user_id": user_id,
        "expense_id": expense_id,
        "category_id": category_id,
        "paymethod_id": paymethod_id,
    }


def test_modify_expense_success(modify_dependencies):
    dependencies = modify_dependencies

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Success"
    assert result.error is None
    assert result.alert is None

    expense = dependencies["expense"]

    assert expense.category_id == dependencies["category_id"]
    assert expense.paymethod_id == dependencies["paymethod_id"]
    assert expense.amount_cop == Decimal("50000")
    assert expense.date == date(2026, 12, 13)

    dependencies["repo"].save.assert_called_once_with(expense)

    dependencies["balance_manager"].verify_category_limit.assert_called_once_with(
        dependencies["user_id"],
        dependencies["category_id"],
        Decimal("50000"),
    )


@pytest.mark.parametrize(
    "invalid_amount",
    [
        Decimal("0"),
        Decimal("-100"),
        Decimal("NaN"),
        Decimal("Infinity"),
    ],
)
def test_modify_expense_rejects_invalid_amount(
    modify_dependencies,
    invalid_amount,
):
    dependencies = modify_dependencies
    dependencies["data"].amount_cop = invalid_amount

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()
    dependencies["balance_manager"].verify_category_limit.assert_not_called()


def test_modify_expense_rejects_nonexistent_expense(modify_dependencies):
    dependencies = modify_dependencies
    dependencies["repo"].expenses.get_by_id.return_value = None

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_expense_rejects_expense_from_another_user(
    modify_dependencies,
):
    dependencies = modify_dependencies
    dependencies["expense"].user_id = uuid4()

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_expense_rejects_deleted_expense(modify_dependencies):
    dependencies = modify_dependencies
    dependencies["expense"].record_state = "Deleted"

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_expense_rejects_nonexistent_category(modify_dependencies):
    dependencies = modify_dependencies
    dependencies["repo"].categories.get_by_id.return_value = None

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_expense_rejects_inactive_category(modify_dependencies):
    dependencies = modify_dependencies
    dependencies["category"].is_active = False

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_expense_rejects_nonexistent_paymethod(modify_dependencies):
    dependencies = modify_dependencies
    dependencies["repo"].paymethods.get_by_id.return_value = None

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_expense_rejects_inactive_paymethod(modify_dependencies):
    dependencies = modify_dependencies
    dependencies["paymethod"].is_active = False

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Rejected"
    assert result.error == "InvalidData"

    dependencies["repo"].save.assert_not_called()


def test_modify_expense_returns_storage_error_when_save_fails(
    modify_dependencies,
):
    dependencies = modify_dependencies
    dependencies["repo"].save.side_effect = RuntimeError(
        "Database connection failed"
    )

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
        dependencies["data"],
        dependencies["user_id"],
    )

    assert result.status == "Failed"
    assert result.error == "StorageError"

    dependencies["repo"].save.assert_called_once()
    dependencies["balance_manager"].verify_category_limit.assert_not_called()


def test_modify_expense_returns_overrun_alert(modify_dependencies):
    dependencies = modify_dependencies

    dependencies["balance_manager"].verify_category_limit.return_value = (
        SimpleNamespace(is_overrun=True)
    )

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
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
    )

def test_modify_expense_updates_only_provided_fields(modify_dependencies):
    dependencies = modify_dependencies

    original_category = dependencies["expense"].category_id
    original_paymethod = dependencies["expense"].paymethod_id
    original_date = dependencies["expense"].date

    partial_data = SimpleNamespace(
        amount_cop=Decimal("75000"),
        model_fields_set={"amount_cop"},
    )

    result = dependencies["service"].modify_expense(
        dependencies["expense_id"],
        partial_data,
        dependencies["user_id"],
    )

    assert result.status == "Success"

    expense = dependencies["expense"]

    assert expense.amount_cop == Decimal("75000")
    assert expense.category_id == original_category
    assert expense.paymethod_id == original_paymethod
    assert expense.date == original_date

    dependencies["repo"].save.assert_called_once_with(expense)