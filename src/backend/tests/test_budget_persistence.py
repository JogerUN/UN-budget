"""Persistence integration tests for REQ-01 (personal monthly budget).

They exercise ``FinancialRegistryRepository`` against the PostgreSQL test
database (see conftest.py) and assert on the state actually stored:

* AC-01.1 - a valid budget and its category allocations are saved in one
  ``save_all`` call and can be retrieved with all their fields.
* AC-01.2 - a second budget for the same user and month is rejected by the
  ``UNIQUE (user_id, month, year)`` constraint, surfaced as ``DuplicateError``,
  and the existing budget is preserved unchanged.
"""

import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

# --- Project imports: adjust these paths if they differ in the repository ---
from app.models import Budget, CategoryBudget
from app.repositories.exceptions import DuplicateError
# -----------------------------------------------------------------------------

pytestmark = pytest.mark.integration

MONTH = 12
YEAR = 2026


def test_ac_01_1_save_all_persists_budget_with_its_allocations(db_session, repo, user, categories):
    """AC-01.1: a valid monthly budget is stored and can be read back with its fields."""
    # Arrange: a budget for 12/2026 with two allocations in COP, built the way
    # BudgetService builds it before calling save_all (Deliverable 02, diagram 1.1).
    rent, leisure = categories
    user_id, rent_id, leisure_id = user.id, rent.id, leisure.id

    budget = Budget(id=uuid.uuid4(), user_id=user_id, month=MONTH, year=YEAR)
    allocations = [
        CategoryBudget(
            id=uuid.uuid4(),
            budget_id=budget.id,
            category_id=rent_id,
            allocated_amount=Decimal("1250000.50"),
        ),
        CategoryBudget(
            id=uuid.uuid4(),
            budget_id=budget.id,
            category_id=leisure_id,
            allocated_amount=Decimal("200000.00"),
        ),
    ]
    budget_id = budget.id

    # Act: persist the budget and its allocations in a single call.
    repo.save_all([budget, *allocations])

    # Assert: empty the session so every value below is read from PostgreSQL,
    # not from the objects kept in memory.
    db_session.expunge_all()

    stored_budget = repo.budgets.get_by_period(user_id, MONTH, YEAR)
    assert stored_budget is not None
    assert stored_budget.id == budget_id
    assert (stored_budget.user_id, stored_budget.month, stored_budget.year) == (user_id, MONTH, YEAR)
    assert stored_budget.currency == "COP"  # BR-06: default currency of every budget

    stored_allocations = {
        allocation.category_id: allocation.allocated_amount
        for allocation in repo.category_budgets.list_by_budget(budget_id)
    }
    assert stored_allocations == {
        rent_id: Decimal("1250000.50"),
        leisure_id: Decimal("200000.00"),
    }
    # NUMERIC(14, 2) must come back as Decimal (exact COP amounts), never as float.
    assert all(isinstance(amount, Decimal) for amount in stored_allocations.values())


def test_ac_01_2_duplicate_month_is_rejected_and_existing_budget_is_preserved(
    db_session, repo, user, categories
):
    """AC-01.2: a second budget for the same user and month is rejected; the first one stays."""
    # Arrange: the user already has a budget for 12/2026 with one allocation.
    # It is inserted directly, without the repository method under test.
    rent, leisure = categories
    user_id, rent_id, leisure_id = user.id, rent.id, leisure.id

    existing_budget = Budget(id=uuid.uuid4(), user_id=user_id, month=MONTH, year=YEAR)
    existing_allocation = CategoryBudget(
        id=uuid.uuid4(),
        budget_id=existing_budget.id,
        category_id=rent_id,
        allocated_amount=Decimal("900000.00"),
    )
    db_session.add_all([existing_budget, existing_allocation])
    db_session.flush()
    existing_budget_id = existing_budget.id

    duplicate_budget = Budget(id=uuid.uuid4(), user_id=user_id, month=MONTH, year=YEAR)
    duplicate_allocation = CategoryBudget(
        id=uuid.uuid4(),
        budget_id=duplicate_budget.id,
        category_id=leisure_id,
        allocated_amount=Decimal("50000.00"),
    )

    # Act: try to save another budget for the same period, as BudgetService would.
    # The SAVEPOINT keeps the failed INSERT from discarding the arranged data:
    # when the error propagates, only this block is rolled back.
    with pytest.raises(DuplicateError):
        with db_session.begin_nested():
            repo.save_all([duplicate_budget, duplicate_allocation])

    # Assert: the database still holds exactly one budget for that user and
    # month, the original one, with its allocation unchanged.
    db_session.expunge_all()

    budgets_in_period = db_session.scalars(
        select(Budget).where(
            Budget.user_id == user_id,
            Budget.month == MONTH,
            Budget.year == YEAR,
        )
    ).all()
    assert [budget.id for budget in budgets_in_period] == [existing_budget_id]

    remaining_allocations = repo.category_budgets.list_by_budget(existing_budget_id)
    assert [
        (allocation.category_id, allocation.allocated_amount)
        for allocation in remaining_allocations
    ] == [(rent_id, Decimal("900000.00"))]
    