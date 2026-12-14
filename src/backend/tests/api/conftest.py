import os
from collections.abc import Generator
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

for _key, _value in {
    "POSTGRES_HOST": "localhost",
    "POSTGRES_USER": "test",
    "POSTGRES_PASSWORD": "test",
    "POSTGRES_DB": "test",
}.items():
    os.environ.setdefault(_key, _value)

from app.api.deps import (  # noqa: E402
    get_auth_service,
    get_balance_manager,
    get_budget_service,
    get_category_service,
    get_finance_repo,
    get_modify_expense,
    get_modify_income,
    get_paymethod_service,
    get_program_income,
    get_query_expenses,
    get_register_expense,
    get_register_income,
    get_remove_expense,
    get_remove_income,
)
from app.core.security import DEV_TEST_USER_ID  # noqa: E402
from app.db.session import get_db  # noqa: E402
import app.main as app_main  # noqa: E402
from app.main import app  # noqa: E402
from app.models.enums import (  # noqa: E402
    CategoryType,
    ExpenseState,
    IncomeState,
    PayMethodType,
)
from app.repositories.contracts import RegistrationResult  # noqa: E402
from app.repositories.exceptions import DuplicateError  # noqa: E402
from app.schemas.balance import CategoryBalanceItem, MonthlyBalanceResponse  # noqa: E402


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _override_get_db() -> Generator[MagicMock, None, None]:
    yield MagicMock()


class FakeBudget:
    def __init__(self, user_id: UUID, month: int, year: int) -> None:
        self.id = uuid4()
        self.user_id = user_id
        self.month = month
        self.year = year
        self.currency = "COP"
        self.created_at = _now()
        self.category_budgets: list[SimpleNamespace] = []

    def get_total_budgeted(self) -> Decimal:
        return sum((cb.allocated_amount for cb in self.category_budgets), Decimal("0.00"))


@dataclass
class FakeStore:
    users: dict[UUID, SimpleNamespace] = field(default_factory=dict)
    passwords: dict[UUID, str] = field(default_factory=dict)
    categories: dict[UUID, SimpleNamespace] = field(default_factory=dict)
    paymethods: dict[UUID, SimpleNamespace] = field(default_factory=dict)
    budgets: dict[UUID, FakeBudget] = field(default_factory=dict)
    expenses: dict[UUID, SimpleNamespace] = field(default_factory=dict)
    incomes: dict[UUID, SimpleNamespace] = field(default_factory=dict)

    default_category_id: UUID = field(init=False)
    default_paymethod_id: UUID = field(init=False)

    def __post_init__(self) -> None:
        self.users[DEV_TEST_USER_ID] = SimpleNamespace(
            id=DEV_TEST_USER_ID,
            first_name="Demo",
            last_name="User",
            email="dev@unbudget.example.com",
            registration_date=_now(),
        )
        self.passwords[DEV_TEST_USER_ID] = "dev-password"

        default_cat = SimpleNamespace(
            id=uuid4(),
            user_id=DEV_TEST_USER_ID,
            name="Alimentación",
            type=CategoryType.NEED,
            is_custom=False,
            is_active=True,
        )
        self.categories[default_cat.id] = default_cat
        self.default_category_id = default_cat.id

        default_pm = SimpleNamespace(
            id=uuid4(),
            user_id=DEV_TEST_USER_ID,
            name="Efectivo",
            type=PayMethodType.CASH,
            is_active=True,
        )
        self.paymethods[default_pm.id] = default_pm
        self.default_paymethod_id = default_pm.id

    def _category_spent(self, user_id: UUID, category_id: UUID, month: int, year: int) -> Decimal:
        return sum(
            (
                exp.amount_cop
                for exp in self.expenses.values()
                if exp.user_id == user_id
                and exp.category_id == category_id
                and exp.record_state == ExpenseState.ACTIVE
                and exp.date.month == month
                and exp.date.year == year
            ),
            Decimal("0.00"),
        )

    def is_overrun(self, user_id: UUID, category_id: UUID, target_date: date) -> bool:
        budget = next(
            (
                b
                for b in self.budgets.values()
                if b.user_id == user_id
                and b.month == target_date.month
                and b.year == target_date.year
            ),
            None,
        )
        if budget is None:
            return False
        alloc = next(
            (cb for cb in budget.category_budgets if cb.category_id == category_id),
            None,
        )
        if alloc is None:
            return False
        return (
            self._category_spent(user_id, category_id, target_date.month, target_date.year)
            > alloc.allocated_amount
        )


class FakeAuthService:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def register_user(self, *, first_name: str, last_name: str, email: str, password: str):
        norm = email.strip().lower()
        if any(u.email == norm for u in self.store.users.values()):
            raise DuplicateError("User", "email", "Email is already registered")
        user = SimpleNamespace(
            id=uuid4(),
            first_name=first_name.strip(),
            last_name=last_name.strip(),
            email=norm,
            registration_date=_now(),
        )
        self.store.users[user.id] = user
        self.store.passwords[user.id] = password
        return user

    def authenticate(self, *, email: str, password: str):
        norm = email.strip().lower()
        for user in self.store.users.values():
            if user.email == norm and self.store.passwords.get(user.id) == password:
                return user
        return None

    def get_user(self, user_id: UUID):
        return self.store.users.get(user_id)


class FakeCategoryService:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def list_categories(self, user_id: UUID, *, category_type=None, only_active: bool = True):
        return [
            cat
            for cat in self.store.categories.values()
            if cat.user_id == user_id
            and (not only_active or cat.is_active)
            and (category_type is None or cat.type == CategoryType(category_type))
        ]

    def create_category(self, user_id: UUID, *, name: str, category_type: str):
        if any(
            c.user_id == user_id and c.is_active and c.name == name.strip()
            for c in self.store.categories.values()
        ):
            raise DuplicateError("Category", "name", "Duplicate category")
        cat = SimpleNamespace(
            id=uuid4(),
            user_id=user_id,
            name=name.strip(),
            type=CategoryType(category_type),
            is_custom=True,
            is_active=True,
        )
        self.store.categories[cat.id] = cat
        return cat

    def update_category(self, category_id: UUID, user_id: UUID, *, name=None, category_type=None):
        cat = self.store.categories.get(category_id)
        if cat is None or cat.user_id != user_id:
            return None
        if name is not None:
            cat.name = name.strip()
        if category_type is not None:
            cat.type = CategoryType(category_type)
        return cat

    def deactivate_category(self, category_id: UUID, user_id: UUID):
        cat = self.store.categories.get(category_id)
        if cat is None or cat.user_id != user_id:
            return None
        if not cat.is_custom:
            raise ValueError("Cannot delete default category")
        cat.is_active = False
        return cat


class FakePayMethodService:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def list_paymethods(self, user_id: UUID, *, paymethod_type=None, only_active: bool = True):
        return [
            pm
            for pm in self.store.paymethods.values()
            if pm.user_id == user_id
            and (not only_active or pm.is_active)
            and (paymethod_type is None or pm.type == PayMethodType(paymethod_type))
        ]

    def create_paymethod(self, user_id: UUID, *, name: str, paymethod_type: str):
        if any(
            pm.user_id == user_id and pm.name == name.strip()
            for pm in self.store.paymethods.values()
        ):
            raise DuplicateError("PayMethod", "name", "Duplicate paymethod")
        pm = SimpleNamespace(
            id=uuid4(),
            user_id=user_id,
            name=name.strip(),
            type=PayMethodType(paymethod_type),
            is_active=True,
        )
        self.store.paymethods[pm.id] = pm
        return pm

    def update_paymethod(
        self, paymethod_id: UUID, user_id: UUID, *, name=None, paymethod_type=None, is_active=None
    ):
        pm = self.store.paymethods.get(paymethod_id)
        if pm is None or pm.user_id != user_id:
            return None
        if name is not None:
            pm.name = name.strip()
        if paymethod_type is not None:
            pm.type = PayMethodType(paymethod_type)
        if is_active is not None:
            pm.is_active = is_active
        return pm

    def deactivate_paymethod(self, paymethod_id: UUID, user_id: UUID):
        pm = self.store.paymethods.get(paymethod_id)
        if pm is None or pm.user_id != user_id:
            return None
        pm.is_active = False
        return pm


class FakeBudgetService:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def _apply_allocations(self, budget: FakeBudget, user_id: UUID, allocations) -> None:
        for item in allocations:
            cat = self.store.categories.get(item.category_id)
            if cat is None or cat.user_id != user_id or not cat.is_active:
                raise ValueError(f"Invalid or inactive category: {item.category_id}")
            existing = next(
                (cb for cb in budget.category_budgets if cb.category_id == cat.id), None
            )
            if existing is not None:
                existing.allocated_amount = Decimal(item.allocated_amount).quantize(Decimal("0.01"))
            else:
                budget.category_budgets.append(
                    SimpleNamespace(
                        id=uuid4(),
                        category_id=cat.id,
                        category=cat,
                        allocated_amount=Decimal(item.allocated_amount).quantize(Decimal("0.01")),
                    )
                )

    def define_monthly_budget(self, user_id: UUID, month: int, year: int, allocations):
        if self.get_budget_by_period(user_id, month, year) is not None:
            raise DuplicateError("Budget", "month,year", "Budget already exists")
        budget = FakeBudget(user_id=user_id, month=month, year=year)
        self._apply_allocations(budget, user_id, allocations)
        self.store.budgets[budget.id] = budget
        return budget

    def list_budgets(self, user_id: UUID, *, year=None):
        return [
            b
            for b in self.store.budgets.values()
            if b.user_id == user_id and (year is None or b.year == year)
        ]

    def get_budget_total(self, budget_id: UUID) -> Decimal:
        budget = self.store.budgets.get(budget_id)
        return budget.get_total_budgeted() if budget is not None else Decimal("0.00")

    def get_budget_by_period(self, user_id: UUID, month: int, year: int):
        return next(
            (
                b
                for b in self.store.budgets.values()
                if b.user_id == user_id and b.month == month and b.year == year
            ),
            None,
        )

    def get_budget(self, budget_id: UUID, user_id: UUID):
        budget = self.store.budgets.get(budget_id)
        if budget is None or budget.user_id != user_id:
            return None
        return budget

    def update_budget(self, budget_id: UUID, user_id: UUID, allocations):
        budget = self.get_budget(budget_id, user_id)
        if budget is None:
            return None
        self._apply_allocations(budget, user_id, allocations)
        return budget

    def delete_budget(self, budget_id: UUID, user_id: UUID) -> bool:
        budget = self.get_budget(budget_id, user_id)
        if budget is None:
            return False
        del self.store.budgets[budget_id]
        return True


class FakeBalanceManager:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def get_monthly_balance(self, user_id: UUID, month: int, year: int) -> MonthlyBalanceResponse:
        budget = next(
            (
                b
                for b in self.store.budgets.values()
                if b.user_id == user_id and b.month == month and b.year == year
            ),
            None,
        )
        allocated: dict[UUID, Decimal] = {}
        if budget is not None:
            for cb in budget.category_budgets:
                allocated[cb.category_id] = cb.allocated_amount

        spent_by_cat: dict[UUID, Decimal] = {}
        for exp in self.store.expenses.values():
            if (
                exp.user_id == user_id
                and exp.record_state == ExpenseState.ACTIVE
                and exp.date.month == month
                and exp.date.year == year
            ):
                spent_by_cat[exp.category_id] = (
                    spent_by_cat.get(exp.category_id, Decimal("0.00")) + exp.amount_cop
                )

        categories: list[CategoryBalanceItem] = []
        for cat_id in set(allocated) | set(spent_by_cat):
            cat = self.store.categories[cat_id]
            alloc = allocated.get(cat_id, Decimal("0.00"))
            spent = spent_by_cat.get(cat_id, Decimal("0.00"))
            categories.append(
                CategoryBalanceItem(
                    category_id=cat_id,
                    category_name=cat.name,
                    category_type=cat.type.value,
                    allocated_cop=alloc,
                    spent_cop=spent,
                    remaining_cop=alloc - spent,
                    is_overrun=cat_id in allocated and spent > alloc,
                )
            )

        total_budgeted = budget.get_total_budgeted() if budget is not None else Decimal("0.00")
        total_spent = sum((c.spent_cop for c in categories), Decimal("0.00"))
        total_received = sum(
            (
                inc.amount_cop
                for inc in self.store.incomes.values()
                if inc.user_id == user_id
                and inc.record_state == IncomeState.RECEIVED
                and inc.actual_date is not None
                and inc.actual_date.month == month
                and inc.actual_date.year == year
            ),
            Decimal("0.00"),
        )
        total_scheduled = sum(
            (
                inc.amount_cop
                for inc in self.store.incomes.values()
                if inc.user_id == user_id
                and inc.record_state == IncomeState.SCHEDULED
                and inc.expected_date.month == month
                and inc.expected_date.year == year
            ),
            Decimal("0.00"),
        )
        return MonthlyBalanceResponse(
            month=month,
            year=year,
            currency="COP",
            total_budgeted_cop=total_budgeted,
            total_spent_cop=total_spent,
            total_received_income_cop=total_received,
            total_scheduled_income_cop=total_scheduled,
            net_balance_cop=total_received - total_spent,
            categories=categories,
        )


class FakeRegisterExpense:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def register_expense(self, data, user_id: UUID) -> RegistrationResult:
        cat = self.store.categories.get(data.category_id)
        pm = self.store.paymethods.get(data.paymethod_id)
        if (
            cat is None
            or cat.user_id != user_id
            or not cat.is_active
            or pm is None
            or pm.user_id != user_id
            or not pm.is_active
        ):
            return RegistrationResult(status="Rejected", error="InvalidData")
        now = _now()
        exp = SimpleNamespace(
            id=uuid4(),
            user_id=user_id,
            category_id=data.category_id,
            paymethod_id=data.paymethod_id,
            amount_cop=data.amount_cop.quantize(Decimal("0.01")),
            date=data.date,
            record_state=ExpenseState.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        self.store.expenses[exp.id] = exp
        overrun = self.store.is_overrun(user_id, exp.category_id, exp.date)
        return RegistrationResult(
            status="Success",
            alert="Overrun" if overrun else None,
            entity=exp,
        )


class FakeModifyExpense:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def modify_expense(self, expense_id: UUID, changes, user_id: UUID) -> RegistrationResult:
        exp = self.store.expenses.get(expense_id)
        if exp is None or exp.user_id != user_id or exp.record_state != ExpenseState.ACTIVE:
            return RegistrationResult(status="Rejected", error="InvalidData")
        if changes.category_id is not None:
            exp.category_id = changes.category_id
        if changes.paymethod_id is not None:
            exp.paymethod_id = changes.paymethod_id
        if changes.amount_cop is not None:
            exp.amount_cop = changes.amount_cop.quantize(Decimal("0.01"))
        if changes.date is not None:
            exp.date = changes.date
        exp.updated_at = _now()
        overrun = self.store.is_overrun(user_id, exp.category_id, exp.date)
        return RegistrationResult(
            status="Success",
            alert="Overrun" if overrun else None,
            entity=exp,
        )


class FakeRemoveExpense:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def remove_expense(self, expense_id: UUID, user_id: UUID) -> RegistrationResult:
        exp = self.store.expenses.get(expense_id)
        if exp is None or exp.user_id != user_id or exp.record_state == ExpenseState.DELETED:
            return RegistrationResult(status="Rejected", error="InvalidData")
        exp.record_state = ExpenseState.DELETED
        exp.updated_at = _now()
        return RegistrationResult(status="Success", entity=exp)


class FakeQueryExpenses:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def get_expense(self, expense_id: UUID, user_id: UUID):
        exp = self.store.expenses.get(expense_id)
        if exp is None or exp.user_id != user_id or exp.record_state == ExpenseState.DELETED:
            return None
        return exp

    def list_expenses(self, user_id: UUID, filters, *, limit: int = 50, offset: int = 0):
        rows = [
            exp
            for exp in self.store.expenses.values()
            if exp.user_id == user_id and exp.record_state == ExpenseState.ACTIVE
        ]
        if filters.date_from is not None:
            rows = [r for r in rows if r.date >= filters.date_from]
        if filters.date_to is not None:
            rows = [r for r in rows if r.date <= filters.date_to]
        if filters.category_id is not None:
            rows = [r for r in rows if r.category_id == filters.category_id]
        if filters.paymethod_id is not None:
            rows = [r for r in rows if r.paymethod_id == filters.paymethod_id]
        rows.sort(key=lambda r: r.date, reverse=True)
        return rows[offset : offset + limit], len(rows)


class FakeRegisterIncome:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def register_income(self, data, user_id: UUID) -> RegistrationResult:
        now = _now()
        inc = SimpleNamespace(
            id=uuid4(),
            user_id=user_id,
            source=data.source,
            amount_cop=data.amount_cop.quantize(Decimal("0.01")),
            expected_date=data.expected_date,
            actual_date=data.actual_date,
            record_state=IncomeState.RECEIVED,
            created_at=now,
            updated_at=now,
        )
        self.store.incomes[inc.id] = inc
        return RegistrationResult(status="Success", entity=inc)


class FakeProgramIncome:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def program_income(self, data, user_id: UUID) -> RegistrationResult:
        now = _now()
        inc = SimpleNamespace(
            id=uuid4(),
            user_id=user_id,
            source=data.source,
            amount_cop=data.amount_cop.quantize(Decimal("0.01")),
            expected_date=data.expected_date,
            actual_date=None,
            record_state=IncomeState.SCHEDULED,
            created_at=now,
            updated_at=now,
        )
        self.store.incomes[inc.id] = inc
        return RegistrationResult(status="Success", entity=inc)


class FakeModifyIncome:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def modify_income(self, income_id: UUID, changes, user_id: UUID) -> RegistrationResult:
        inc = self.store.incomes.get(income_id)
        if inc is None or inc.user_id != user_id or inc.record_state == IncomeState.DELETED:
            return RegistrationResult(status="Rejected", error="InvalidData")
        if changes.source is not None:
            inc.source = changes.source
        if changes.amount_cop is not None:
            inc.amount_cop = changes.amount_cop.quantize(Decimal("0.01"))
        if changes.expected_date is not None:
            inc.expected_date = changes.expected_date
        if changes.actual_date is not None:
            inc.actual_date = changes.actual_date
        if changes.record_state is not None:
            inc.record_state = IncomeState(changes.record_state)
        inc.updated_at = _now()
        return RegistrationResult(status="Success", entity=inc)


class FakeRemoveIncome:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def remove_income(self, income_id: UUID, user_id: UUID) -> RegistrationResult:
        inc = self.store.incomes.get(income_id)
        if inc is None or inc.user_id != user_id or inc.record_state == IncomeState.DELETED:
            return RegistrationResult(status="Rejected", error="InvalidData")
        inc.record_state = IncomeState.DELETED
        inc.updated_at = _now()
        return RegistrationResult(status="Success", entity=inc)


class FakeIncomeQueries:
    def __init__(self, store: FakeStore) -> None:
        self.store = store

    def get_by_id(self, income_id: UUID, user_id: UUID):
        inc = self.store.incomes.get(income_id)
        if inc is None or inc.user_id != user_id or inc.record_state == IncomeState.DELETED:
            return None
        return inc

    def _filter(self, user_id: UUID, filters):
        rows = [
            inc
            for inc in self.store.incomes.values()
            if inc.user_id == user_id and inc.record_state != IncomeState.DELETED
        ]
        if filters.record_state is not None:
            rows = [r for r in rows if r.record_state == filters.record_state]
        if filters.date_from is not None:
            rows = [r for r in rows if (r.actual_date or r.expected_date) >= filters.date_from]
        if filters.date_to is not None:
            rows = [r for r in rows if (r.actual_date or r.expected_date) <= filters.date_to]
        return rows

    def list_by_user(self, user_id: UUID, filters, *, limit: int = 50, offset: int = 0):
        rows = self._filter(user_id, filters)
        rows.sort(key=lambda r: r.actual_date or r.expected_date, reverse=True)
        return rows[offset : offset + limit]

    def count_by_user(self, user_id: UUID, filters) -> int:
        return len(self._filter(user_id, filters))


@pytest.fixture()
def fake_store() -> FakeStore:
    return FakeStore()


@pytest.fixture()
def client(
    fake_store: FakeStore, monkeypatch: pytest.MonkeyPatch
) -> Generator[TestClient, None, None]:
    monkeypatch.setattr(app_main, "db_disponible", lambda: False)
    fake_finance_repo = SimpleNamespace(incomes=FakeIncomeQueries(fake_store))
    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_finance_repo] = lambda: fake_finance_repo
    app.dependency_overrides[get_auth_service] = lambda: FakeAuthService(fake_store)
    app.dependency_overrides[get_category_service] = lambda: FakeCategoryService(fake_store)
    app.dependency_overrides[get_paymethod_service] = lambda: FakePayMethodService(fake_store)
    app.dependency_overrides[get_budget_service] = lambda: FakeBudgetService(fake_store)
    app.dependency_overrides[get_balance_manager] = lambda: FakeBalanceManager(fake_store)
    app.dependency_overrides[get_register_expense] = lambda: FakeRegisterExpense(fake_store)
    app.dependency_overrides[get_modify_expense] = lambda: FakeModifyExpense(fake_store)
    app.dependency_overrides[get_remove_expense] = lambda: FakeRemoveExpense(fake_store)
    app.dependency_overrides[get_query_expenses] = lambda: FakeQueryExpenses(fake_store)
    app.dependency_overrides[get_register_income] = lambda: FakeRegisterIncome(fake_store)
    app.dependency_overrides[get_program_income] = lambda: FakeProgramIncome(fake_store)
    app.dependency_overrides[get_modify_income] = lambda: FakeModifyIncome(fake_store)
    app.dependency_overrides[get_remove_income] = lambda: FakeRemoveIncome(fake_store)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
