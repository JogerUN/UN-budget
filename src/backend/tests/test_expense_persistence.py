"""Persistence integration tests for REQ-02 (expense registration).

They exercise ``FinancialRegistryRepository`` against the PostgreSQL test
database (see conftest.py) and assert on the state actually stored:

* Main flow (US-1 scenario 2, US-3 scenario 1, BR-02) - an expense that pushes
  its category over the monthly limit is still stored with all its fields, and
  the category total for that month includes it, so the overrun can be detected.
* Rejection (US-3 scenario 2) - an expense with an amount of zero or less is
  rejected by ``CHECK (amount_cop > 0)``, surfaced as
  ``ConstraintViolationError``, and nothing is stored.
"""

import datetime
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

# --- Project imports: adjust these paths if they differ in the repository ---
from app.models import Budget, CategoryBudget, Expense, ExpenseState
from app.repositories.exceptions import ConstraintViolationError
# -----------------------------------------------------------------------------

pytestmark = pytest.mark.integration

DECEMBER_START = datetime.date(2026, 12, 1)
DECEMBER_END = datetime.date(2026, 12, 31)


def build_expense(user_id, category_id, paymethod_id, amount, spent_on, state="Active"):
    """Build an expense the way RegisterExpense does before calling save.

    ``record_state`` is set explicitly, as in Deliverable 01, section 3.4, step 4.
    The audit timestamps are left to the database.
    """
    return Expense(
        id=uuid.uuid4(),
        user_id=user_id,
        category_id=category_id,
        paymethod_id=paymethod_id,
        amount_cop=Decimal(amount),
        date=spent_on,
        record_state=ExpenseState(state),
    )


def test_req_02_expense_over_category_limit_is_stored_and_counted_in_monthly_total(
    db_session, repo, user, categories, paymethod
):
    """BR-02: an expense that exceeds its category limit is stored and counted in the month's total."""
    # Arrange: December 2026 budget with a COP 500,000 limit for "Arriendo" and
    # COP 450,000 already spent in that category (Deliverable 02, section 3,
    # testable example "Valid expense exceeding budget").
    rent, leisure = categories
    user_id, rent_id, leisure_id, paymethod_id = user.id, rent.id, leisure.id, paymethod.id

    december_budget = Budget(id=uuid.uuid4(), user_id=user_id, month=12, year=2026)
    db_session.add_all(
        [
            december_budget,
            CategoryBudget(
                id=uuid.uuid4(),
                budget_id=december_budget.id,
                category_id=rent_id,
                allocated_amount=Decimal("500000.00"),
            ),
            build_expense(user_id, rent_id, paymethod_id, "450000.00", datetime.date(2026, 12, 5)),
            # Records that must NOT count towards the December total of "Arriendo":
            build_expense(
                user_id, rent_id, paymethod_id, "300000.00", datetime.date(2026, 12, 6), state="Deleted"
            ),
            build_expense(user_id, rent_id, paymethod_id, "200000.00", datetime.date(2026, 11, 28)),
            build_expense(user_id, leisure_id, paymethod_id, "70000.00", datetime.date(2026, 12, 7)),
        ]
    )
    db_session.flush()

    new_expense = build_expense(user_id, rent_id, paymethod_id, "100000.00", datetime.date(2026, 12, 10))
    new_expense_id = new_expense.id

    # Act: store the expense the way RegisterExpense does (Deliverable 01, section 3.4, step 5).
    repo.save(new_expense)

    # Assert: empty the session so every value below is read from PostgreSQL.
    db_session.expunge_all()

    stored = repo.expenses.get_by_id(new_expense_id, user_id)
    assert stored is not None
    assert (stored.user_id, stored.category_id, stored.paymethod_id) == (user_id, rent_id, paymethod_id)
    assert stored.amount_cop == Decimal("100000.00")
    assert isinstance(stored.amount_cop, Decimal)
    assert stored.date == datetime.date(2026, 12, 10)
    assert stored.record_state == ExpenseState("Active")
    # The audit timestamps are assigned by the database, not by the code (Deliverable 02, section 3).
    assert stored.created_at is not None
    assert stored.updated_at is not None

    # 450,000 + 100,000. The deleted expense, the November expense and the
    # expense of another category are excluded.
    december_total = repo.expenses.sum_for_category(user_id, rent_id, DECEMBER_START, DECEMBER_END)
    assert december_total == Decimal("550000.00")

    # The stored data shows the overrun that BalanceManager reports as "Overrun".
    stored_budget = repo.budgets.get_by_period(user_id, 12, 2026)
    rent_limit = repo.category_budgets.get_by_budget_and_category(stored_budget.id, rent_id)
    assert rent_limit.allocated_amount == Decimal("500000.00")
    assert december_total > rent_limit.allocated_amount


@pytest.mark.parametrize(
    "invalid_amount",
    [Decimal("0.00"), Decimal("-15000.00")],
    ids=["zero", "negative"],
)
def test_req_02_expense_with_invalid_amount_is_rejected_and_nothing_is_stored(
    db_session, repo, user, categories, paymethod, invalid_amount
):
    """US-3 scenario 2: an amount of zero or less is rejected and no expense is stored."""
    # Arrange: the user already has one active expense of COP 450,000 in "Arriendo".
    # It is inserted directly, without the repository method under test.
    rent, _ = categories
    user_id, rent_id, paymethod_id = user.id, rent.id, paymethod.id

    existing_expense = build_expense(user_id, rent_id, paymethod_id, "450000.00", datetime.date(2026, 12, 5))
    db_session.add(existing_expense)
    db_session.flush()
    existing_expense_id = existing_expense.id

    invalid_expense = build_expense(user_id, rent_id, paymethod_id, invalid_amount, datetime.date(2026, 12, 10))

    # Act: try to store it. The SAVEPOINT keeps the failed INSERT from
    # discarding the arranged data: only this block is rolled back.
    with pytest.raises(ConstraintViolationError):
        with db_session.begin_nested():
            repo.save(invalid_expense)

    # Assert: the only stored expense of the user is the one that existed
    # before, and the category total did not change.
    db_session.expunge_all()

    stored_expense_ids = db_session.scalars(select(Expense.id).where(Expense.user_id == user_id)).all()
    assert stored_expense_ids == [existing_expense_id]

    december_total = repo.expenses.sum_for_category(user_id, rent_id, DECEMBER_START, DECEMBER_END)
    assert december_total == Decimal("450000.00")
    