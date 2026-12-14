"""FastAPI dependency factories wiring Routers -> Services -> Repositories."""
from __future__ import annotations

from fastapi import Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Expense, ExpenseState, Income, IncomeState
from app.repositories import (
    ConstraintViolationError,
    DuplicateError,
    FinancialRegistryRepository,
    ReferenceNotFoundError,
    UserRepository,
)
from app.services.auth import AuthService
from app.services.balances import BalanceManager
from app.services.budgets import BudgetService
from app.services.categories import CategoryService
from app.services.expenses import (
    ModifyExpense,
    QueryExpenses,
    RegisterExpense,
    RemoveExpense,
)
from app.services.incomes import (
    ModifyIncome,
    ProgramIncome,
    RegisterIncome,
    RemoveIncome,
)
from app.services.paymethods import PayMethodService

_INVALID_DATA_EXCEPTIONS = (
    DuplicateError,
    ConstraintViolationError,
    ReferenceNotFoundError,
)


def get_finance_repo(db: Session = Depends(get_db)) -> FinancialRegistryRepository:
    return FinancialRegistryRepository(db)


def get_user_repo(db: Session = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


def get_balance_manager(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
) -> BalanceManager:
    return BalanceManager(repo)


def get_register_expense(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
    balance_manager: BalanceManager = Depends(get_balance_manager),
) -> RegisterExpense:
    return RegisterExpense(
        repo=repo,
        balance_manager=balance_manager,
        expense_model=Expense,
        active_expense_state=ExpenseState.ACTIVE,
        invalid_data_exceptions=_INVALID_DATA_EXCEPTIONS,
    )


def get_modify_expense(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
    balance_manager: BalanceManager = Depends(get_balance_manager),
) -> ModifyExpense:
    return ModifyExpense(
        repo=repo,
        balance_manager=balance_manager,
        active_expense_state=ExpenseState.ACTIVE,
        invalid_data_exceptions=_INVALID_DATA_EXCEPTIONS,
    )


def get_remove_expense(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
) -> RemoveExpense:
    return RemoveExpense(
        repo=repo,
        deleted_expense_state=ExpenseState.DELETED,
        invalid_data_exceptions=_INVALID_DATA_EXCEPTIONS,
    )


def get_query_expenses(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
) -> QueryExpenses:
    return QueryExpenses(repo=repo)


def get_register_income(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
) -> RegisterIncome:
    return RegisterIncome(
        repo=repo,
        income_model=Income,
        received_income_state=IncomeState.RECEIVED,
    )


def get_program_income(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
) -> ProgramIncome:
    return ProgramIncome(
        repo=repo,
        income_model=Income,
        scheduled_income_state=IncomeState.SCHEDULED,
    )


def get_modify_income(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
) -> ModifyIncome:
    return ModifyIncome(
        repo=repo,
        scheduled_income_state=IncomeState.SCHEDULED,
        received_income_state=IncomeState.RECEIVED,
        deleted_income_state=IncomeState.DELETED,
    )


def get_remove_income(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
) -> RemoveIncome:
    return RemoveIncome(
        repo=repo,
        deleted_income_state=IncomeState.DELETED,
        invalid_data_exceptions=_INVALID_DATA_EXCEPTIONS,
    )


def get_category_service(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
) -> CategoryService:
    return CategoryService(repo=repo)


def get_paymethod_service(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
) -> PayMethodService:
    return PayMethodService(repo=repo)


def get_budget_service(
    repo: FinancialRegistryRepository = Depends(get_finance_repo),
) -> BudgetService:
    return BudgetService(repo=repo)


def get_auth_service(
    users_repo: UserRepository = Depends(get_user_repo),
    finance_repo: FinancialRegistryRepository = Depends(get_finance_repo),
) -> AuthService:
    return AuthService(users_repo=users_repo, finance_repo=finance_repo)
