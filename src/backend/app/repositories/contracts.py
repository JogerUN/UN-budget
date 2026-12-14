"""
UN-Budget repository contract (FastAPI + SQLAlchemy 2.x, synchronous).

Aligned with:
- 01_Architectural_and_Detailed_Design.md (User Repository and Finance Repository
  components; classes BudgetService, BudgetRegister, RegisterExpense...)
- 02_Interaction_and_Data_Design.md (diagrams 1.1 and 1.2, data model,
  data ownership §2.3 and rules §2.4)

Common rules:
- Built with a Session. They never create or close sessions.
- The domain entities ARE the ORM models. They are written with save(entity):
  add() + flush(). NEVER commit()/rollback(): get_db does that per request.
- get_by_* returns the entity or None. list_* returns a list. sum_* returns Decimal.
- All financial data is filtered by user_id (Need-01).
- Expense/Income: soft delete with record_state = Deleted (REQ-11). No physical DELETE.
- PayMethod and Category: deactivated with is_active = False. No physical DELETE.
- UserRepository has no delete (decision 11, temporary).
- Amounts are Decimal, always COP (BR-06). created_at/updated_at are set by the database.
- They apply no business rules; they only translate database constraint violations
  into the exceptions below.

Team's public contract: docs/contracts/repositories.md (it prevails if they differ).
Naming: snake_case methods/attributes, PascalCase classes (docs/decisions/naming_convention.md).

Who uses what (team contract):
- UserRepository .... User Management
- .budgets .......... BudgetService, DefineBudget, ModifyBudget, RemoveBudget
- .category_budgets . BudgetService, DefineBudget, ModifyBudget, BalanceManager
- .categories ....... BudgetRegister, AddCategory, ModifyCategory, RemoveCategory
- .paymethods ....... Account & Payment Method Manager (its validate_paymethod serves
                      RegisterExpense and ModifyExpense: 01 §2.2, 02 §2.3)
- .expenses ......... RegisterExpense, ModifyExpense, RemoveExpense, BalanceManager
- .incomes .......... RegisterIncome, ProgramIncome, ModifyIncome, RemoveIncome, BalanceManager

Location: app/repositories/contracts.py
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Literal, Optional, Protocol, Sequence, TypeVar
from uuid import UUID

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from app.models import (
        Budget,
        Category,
        CategoryBudget,
        Expense,
        Income,
        PayMethod,
        User,
    )

T = TypeVar("T")  # any financial entity; same name as in repositories.md


# ---------------------------------------------------------------------------
# Exceptions  (app/repositories/exceptions.py)
#
# How services map them: consumption rule 3 of docs/contracts/repositories.md.
# ---------------------------------------------------------------------------
from app.repositories.exceptions import (  # noqa: E402  (single definition)
    ConstraintViolationError,
    DuplicateError,
    ReferenceNotFoundError,
    RepositoryError,
    StorageError,
)

# ---------------------------------------------------------------------------
# Enums: defined only once, in app/models/enums.py
# ---------------------------------------------------------------------------
from app.models.enums import CategoryType, ExpenseState, IncomeState, PayMethodType  # noqa: E402


# ---------------------------------------------------------------------------
# Auxiliary objects
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class ExpenseFilters:
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    category_id: Optional[UUID] = None
    paymethod_id: Optional[UUID] = None
    record_state: ExpenseState = ExpenseState.ACTIVE


@dataclass(frozen=True)
class IncomeFilters:
    date_from: Optional[date] = None
    date_to: Optional[date] = None
    record_state: Optional[IncomeState] = None  # None = Scheduled + Received (excludes Deleted)


@dataclass(frozen=True)
class CategoryTotal:
    category_id: UUID
    category_name: str
    category_type: CategoryType
    total_amount_cop: Decimal


# Outputs of the action classes / BalanceManager (the repositories do not use
# them, but those classes translate the repository exceptions into them).
# 01 §3.2 and §3.4; 02 §1.2 and §3.
@dataclass(frozen=True)
class RegistrationResult:
    status: Literal["Success", "Rejected", "Failed"]
    error: Optional[str] = None   # "InvalidData" | "StorageError"
    alert: Optional[str] = None   # "Overrun"
    # On "Success": the persisted ORM entity (Expense, Income, ...). Its id and
    # timestamps are already populated after save() (eager_defaults), so the
    # routers can build their response from it. None on "Rejected"/"Failed".
    entity: Optional[Any] = None


@dataclass(frozen=True)
class BudgetLimitStatus:
    is_overrun: bool
    alert: Optional[str] = None   # "Overrun" | None


# ---------------------------------------------------------------------------
# User Repository  (User Repository component) — used by User Management
# ---------------------------------------------------------------------------
class UserRepositoryContract(Protocol):
    def __init__(self, session: Session) -> None: ...

    def get_by_id(self, user_id: UUID) -> Optional[User]: ...

    def get_by_email(self, email: str) -> Optional[User]:
        """Compares the email in lowercase."""

    def exists_by_email(self, email: str) -> bool: ...

    def save(self, user: User) -> User:
        """Creates or updates. Receives only password_hash (never the password).
        Raises DuplicateError(field='email'), StorageError."""
        ...


# ---------------------------------------------------------------------------
# Finance Repository — one part per entity
# ---------------------------------------------------------------------------
class BudgetQueries(Protocol):
    """repo.budgets — Budget Management."""

    def get_by_id(
        self, budget_id: UUID, user_id: UUID, *, with_allocations: bool = False
    ) -> Optional[Budget]:
        """with_allocations=True loads the CategoryBudget rows with selectinload."""

    def get_by_period(self, user_id: UUID, month: int, year: int) -> Optional[Budget]:
        """Backs BudgetService.get_budget(user_id, month, year) and AC-01.2."""

    def list_by_user(self, user_id: UUID, *, year: Optional[int] = None) -> list[Budget]:
        """Year and month descending."""
        ...

    def delete(self, budget: Budget) -> None:
        """Physical delete; its CategoryBudget rows are deleted in cascade. Raises StorageError."""


class CategoryBudgetQueries(Protocol):
    """repo.category_budgets — Budget Management.
    Takes budget_id without user_id: the caller already validated the Budget with
    budgets.get_by_id(budget_id, user_id)."""

    def get_by_budget_and_category(
        self, budget_id: UUID, category_id: UUID
    ) -> Optional[CategoryBudget]: ...

    def list_by_budget(self, budget_id: UUID) -> list[CategoryBudget]: ...

    def sum_allocated(self, budget_id: UUID) -> Decimal:
        """The same total as Budget.get_total_budgeted(), computed in SQL instead of
        over the loaded allocations. Decimal('0') if there are no rows."""
        ...

    def delete(self, category_budget: CategoryBudget) -> None: ...


class CategoryQueries(Protocol):
    """repo.categories — Budget Management (BudgetRegister).

    No delete (decision 8): RemoveCategory sets is_active = False and calls save.
    The category is no longer used in future expenses/budgets; previous expenses
    keep it. Only is_custom = True categories are removed (RemoveCategory rule).
    Default categories are copied to each user at sign-up with is_custom = False
    (decision 3).
    Uniqueness: UNIQUE (user_id, name) WHERE is_active (partial index).
    """

    def get_by_id(self, category_id: UUID, user_id: UUID) -> Optional[Category]:
        """Includes inactive ones (to show old expenses)."""

    def get_by_name(self, user_id: UUID, name: str) -> Optional[Category]:
        """Active ones only."""

    def list_by_user(
        self,
        user_id: UUID,
        *,
        category_type: Optional[CategoryType] = None,
        only_active: bool = True,
    ) -> list[Category]:
        """Backs BudgetRegister.get_categories(user_id). Ordered by name."""
        ...


class PayMethodQueries(Protocol):
    """repo.paymethods — Account & Payment Method Manager. No delete."""

    def get_by_id(self, paymethod_id: UUID, user_id: UUID) -> Optional[PayMethod]: ...

    def get_by_name(self, user_id: UUID, name: str) -> Optional[PayMethod]: ...

    def list_by_user(
        self,
        user_id: UUID,
        *,
        only_active: bool = True,
        paymethod_type: Optional[PayMethodType] = None,
    ) -> list[PayMethod]:
        """Ordered by name."""
        ...


class ExpenseQueries(Protocol):
    """repo.expenses — Transaction Management. No delete (soft delete through save)."""

    def get_by_id(self, expense_id: UUID, user_id: UUID) -> Optional[Expense]:
        """Excludes Deleted."""

    def list_by_user(
        self,
        user_id: UUID,
        filters: ExpenseFilters,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Expense]:
        """Date descending. Active only by default (filters.record_state)."""
        ...

    def count_by_user(
        self, user_id: UUID, filters: ExpenseFilters
    ) -> int: ...

    def sum_for_category(
        self, user_id: UUID, category_id: UUID, date_from: date, date_to: date
    ) -> Decimal:
        """Active only. Used by BalanceManager.verify_category_limit (diagram 1.2); it
        includes the expense just saved because save already flushed it."""
        ...

    def sum_by_category(
        self, user_id: UUID, date_from: date, date_to: date
    ) -> list[CategoryTotal]:
        """Active only. Brings the category name and type. For BalanceManager /
        dashboard (ADR-0006)."""
        ...


class IncomeQueries(Protocol):
    """repo.incomes — Transaction Management. No delete (soft delete through save)."""

    def get_by_id(self, income_id: UUID, user_id: UUID) -> Optional[Income]:
        """Excludes Deleted."""

    def list_by_user(
        self,
        user_id: UUID,
        filters: IncomeFilters,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Income]:
        """Effective date descending (actual_date if received, else expected_date);
        date_from/date_to filter by it too. record_state=None returns Scheduled + Received."""
        ...

    def count_by_user(
        self, user_id: UUID, filters: IncomeFilters
    ) -> int: ...

    def sum_received(self, user_id: UUID, date_from: date, date_to: date) -> Decimal:
        """Received only, by actual_date."""
        ...

    def sum_scheduled(self, user_id: UUID, date_from: date, date_to: date) -> Decimal:
        """Scheduled only, by expected_date."""
        ...


class FinancialRegistryRepositoryContract(Protocol):
    """Finance Repository component. It is the type used by BudgetService
    (budget_repository) and BudgetRegister (category_repository) in 01 §3.2."""

    budgets: BudgetQueries
    category_budgets: CategoryBudgetQueries
    categories: CategoryQueries
    paymethods: PayMethodQueries
    expenses: ExpenseQueries
    incomes: IncomeQueries

    def __init__(self, session: Session) -> None: ...

    def save(self, entity: T) -> T:
        """add + flush of any financial entity (create or update).
        It is the save(...) message of diagrams 1.1 and 1.2.
        Raises DuplicateError, ConstraintViolationError, ReferenceNotFoundError,
        StorageError."""
        ...

    def save_all(self, entities: Sequence[T]) -> list[T]:
        """A single flush. E.g.: Budget + its CategoryBudget rows (BR-01)."""
        ...
