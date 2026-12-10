"""
Contrato de repositories de UN-Budget (FastAPI + SQLAlchemy 2.x, síncrono).

Alineado con:
- 01_Architectural_and_Detailed_Design.md (componentes User Repository y
  Finance Repository; clases BudgetService, BudgetRegister, RegisterExpense...)
- 02_Interaction_and_Data_Design.md (diagramas 1.1 y 1.2, modelo de datos,
  propiedad de datos §2.3 y reglas §2.4)

Reglas comunes:
- Se construyen con una Session. No crean ni cierran sesiones.
- Las entidades de dominio SON los modelos ORM. Se escriben con save(entity):
  add() + flush(). NUNCA commit()/rollback(): eso lo hace get_db por request.
- get_by_* devuelve la entidad o None. list_* devuelve lista. sum_* devuelve Decimal.
- Todo dato financiero se filtra por user_id (Need-01).
- Expense/Income: soft delete con record_state = Deleted (REQ-11). Sin DELETE físico.
- PayMethod y Category: se desactivan con is_active = False. Sin DELETE físico.
- UserRepository no tiene delete (decisión 11, temporal).
- Montos en Decimal, siempre COP (BR-06). created_at/updated_at los pone la BD.
- No aplican reglas de negocio; solo traducen violaciones de restricciones de la BD
  a las excepciones de abajo.

Contrato público del equipo: docs/contracts/repositories.md (manda si difieren).
Nombres: snake_case métodos/atributos, PascalCase clases (docs/decisions/naming_convention.md).

Quién usa qué (contrato del equipo):
- UserRepository .... User Management
- .budgets .......... BudgetService, DefineBudget, ModifyBudget, RemoveBudget
- .category_budgets . BudgetService, DefineBudget, ModifyBudget, BalanceManager
- .categories ....... BudgetRegister, AddCategory, ModifyCategory, RemoveCategory
- .paymethods ....... Account & Payment Method Manager, RegisterExpense, ModifyExpense
- .expenses ......... RegisterExpense, ModifyExpense, RemoveExpense, BalanceManager
- .incomes .......... RegisterIncome, ProgramIncome, ModifyIncome, RemoveIncome, BalanceManager

Ubicación sugerida: app/repositories/contracts.py
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Literal, Optional, Protocol, Sequence, TypeVar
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

E = TypeVar("E")


# ---------------------------------------------------------------------------
# Excepciones  (app/repositories/exceptions.py)
#
# Traducción en las clases de acción:
#   Duplicate / ConstraintViolation / ReferenceNotFound
#       -> RegistrationResult(status=Rejected, error="InvalidData")   (diagrama 1.2)
#       -> ValueError                                                 (diagrama 1.1)
#   StorageError
#       -> RegistrationResult(status=Failed, error="StorageError")    (diagrama 1.2)
#       -> RuntimeError                                               (diagrama 1.1)
# ---------------------------------------------------------------------------
class RepositoryError(Exception):
    """Base de todas las excepciones que lanza un repository."""

    def __init__(self, entity: str, field: Optional[str] = None, message: str = ""):
        self.entity = entity
        self.field = field
        super().__init__(message or f"{entity}: {field or 'error'}")


class DuplicateError(RepositoryError):
    """Viola un UNIQUE (email, nombre de categoría/método de pago, presupuesto del mes)."""


class ConstraintViolationError(RepositoryError):
    """Viola un CHECK o NOT NULL (monto <= 0, Received sin actual_date...)."""


class ReferenceNotFoundError(RepositoryError):
    """Una FK apunta a un registro que no existe."""


class StorageError(RepositoryError):
    """Fallo de la base de datos no atribuible a los datos (conexión, timeout...)."""


# ---------------------------------------------------------------------------
# Enums: definidos una sola vez en app/models/enums.py
# ---------------------------------------------------------------------------
from app.models.enums import CategoryType, ExpenseState, IncomeState, PayMethodType  # noqa: E402


# ---------------------------------------------------------------------------
# Objetos auxiliares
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
    record_state: Optional[IncomeState] = None  # None = Scheduled + Received (excluye Deleted)


@dataclass(frozen=True)
class CategoryTotal:
    category_id: UUID
    category_name: str
    category_type: CategoryType
    total_amount_cop: Decimal


# Salidas de las clases de acción / BalanceManager (no las usa el repository,
# pero traducen sus excepciones). 01 §3.2 y §3.4; 02 §1.2 y §3.
@dataclass(frozen=True)
class RegistrationResult:
    status: Literal["Success", "Rejected", "Failed"]
    error: Optional[str] = None   # "InvalidData" | "StorageError"
    alert: Optional[str] = None   # "Overrun"


@dataclass(frozen=True)
class BudgetLimitStatus:
    is_overrun: bool
    alert: Optional[str] = None   # "Overrun" | None


# ---------------------------------------------------------------------------
# User Repository  (componente User Repository) — usado por User Management
# ---------------------------------------------------------------------------
class UserRepositoryContract(Protocol):
    def __init__(self, session: Session) -> None: ...

    def get_by_id(self, user_id: UUID) -> Optional[User]: ...

    def get_by_email(self, email: str) -> Optional[User]:
        """Compara el email en minúsculas."""

    def exists_by_email(self, email: str) -> bool: ...

    def save(self, user: User) -> User:
        """Crea o actualiza. Solo recibe password_hash (nunca la contraseña).
        Lanza DuplicateError(field='email'), StorageError."""


# ---------------------------------------------------------------------------
# Finance Repository — partes por entidad
# ---------------------------------------------------------------------------
class BudgetQueries(Protocol):
    """repo.budgets — Budget Management."""

    def get_by_id(
        self, budget_id: UUID, user_id: UUID, *, with_allocations: bool = False
    ) -> Optional[Budget]:
        """with_allocations=True carga CategoryBudget con selectinload."""

    def get_by_period(self, user_id: UUID, month: int, year: int) -> Optional[Budget]:
        """Respalda BudgetService.get_budget(user_id, month, year) y AC-01.2."""

    def list_by_user(self, user_id: UUID, *, year: Optional[int] = None) -> list[Budget]:
        """Año y mes descendentes."""

    def delete(self, budget: Budget) -> None:
        """Borrado físico; borra en cascada sus CategoryBudget. Lanza StorageError."""


class CategoryBudgetQueries(Protocol):
    """repo.category_budgets — Budget Management.
    Recibe budget_id sin user_id: el llamador ya validó el Budget con
    budgets.get_by_id(budget_id, user_id)."""

    def get_by_budget_and_category(
        self, budget_id: UUID, category_id: UUID
    ) -> Optional[CategoryBudget]: ...

    def list_by_budget(self, budget_id: UUID) -> list[CategoryBudget]: ...

    def sum_allocated(self, budget_id: UUID) -> Decimal:
        """Respalda Budget.get_total_budgeted(). Decimal('0') si no hay filas."""

    def delete(self, category_budget: CategoryBudget) -> None: ...


class CategoryQueries(Protocol):
    """repo.categories — Budget Management (BudgetRegister).

    Sin delete (decisión 8): RemoveCategory pone is_active = False y llama a save.
    La categoría deja de usarse en gastos/presupuestos futuros; los gastos
    anteriores la conservan. Solo se borran las is_custom = True (regla de
    RemoveCategory). Las categorías por defecto se copian a cada usuario al
    registrarse con is_custom = False (decisión 3).
    Unicidad: UNIQUE (user_id, name) WHERE is_active (índice parcial).
    """

    def get_by_id(self, category_id: UUID, user_id: UUID) -> Optional[Category]:
        """Incluye inactivas (para mostrar gastos antiguos)."""

    def get_by_name(self, user_id: UUID, name: str) -> Optional[Category]:
        """Solo activas."""

    def list_by_user(
        self,
        user_id: UUID,
        *,
        category_type: Optional[CategoryType] = None,
        only_active: bool = True,
    ) -> list[Category]:
        """Respalda BudgetRegister.get_categories(user_id). Ordenado por nombre."""


class PayMethodQueries(Protocol):
    """repo.paymethods — Account & Payment Method Manager. Sin delete."""

    def get_by_id(self, paymethod_id: UUID, user_id: UUID) -> Optional[PayMethod]: ...

    def get_by_name(self, user_id: UUID, name: str) -> Optional[PayMethod]: ...

    def list_by_user(
        self,
        user_id: UUID,
        *,
        only_active: bool = True,
        paymethod_type: Optional[PayMethodType] = None,
    ) -> list[PayMethod]:
        """Ordenado por nombre."""


class ExpenseQueries(Protocol):
    """repo.expenses — Transaction Management. Sin delete (soft delete vía save)."""

    def get_by_id(self, expense_id: UUID, user_id: UUID) -> Optional[Expense]:
        """Excluye Deleted."""

    def list_by_user(
        self,
        user_id: UUID,
        filters: ExpenseFilters = ExpenseFilters(),
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Expense]:
        """Fecha descendente. Por defecto solo Active (filters.record_state)."""

    def count_by_user(
        self, user_id: UUID, filters: ExpenseFilters = ExpenseFilters()
    ) -> int: ...

    def sum_for_category(
        self, user_id: UUID, category_id: UUID, date_from: date, date_to: date
    ) -> Decimal:
        """Solo Active. Usado por BalanceManager.verify_category_limit (diagrama 1.2); incluye el
        gasto recién guardado porque save ya hizo flush."""

    def sum_by_category(
        self, user_id: UUID, date_from: date, date_to: date
    ) -> list[CategoryTotal]:
        """Solo Active. Trae nombre y tipo de la categoría. Para BalanceManager /
        dashboard (ADR-0006)."""


class IncomeQueries(Protocol):
    """repo.incomes — Transaction Management. Sin delete (soft delete vía save)."""

    def get_by_id(self, income_id: UUID, user_id: UUID) -> Optional[Income]:
        """Excluye Deleted."""

    def list_by_user(
        self,
        user_id: UUID,
        filters: IncomeFilters = IncomeFilters(),
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Income]:
        """Fecha descendente. record_state=None devuelve Scheduled + Received."""

    def count_by_user(
        self, user_id: UUID, filters: IncomeFilters = IncomeFilters()
    ) -> int: ...

    def sum_received(self, user_id: UUID, date_from: date, date_to: date) -> Decimal:
        """Solo Received, por actual_date."""

    def sum_scheduled(self, user_id: UUID, date_from: date, date_to: date) -> Decimal:
        """Solo Scheduled, por expected_date."""


class FinancialRegistryRepositoryContract(Protocol):
    """Componente Finance Repository. Es el tipo que usan BudgetService
    (budgetRepository) y BudgetRegister (categoryRepository) en 01 §3.2."""

    budgets: BudgetQueries
    category_budgets: CategoryBudgetQueries
    categories: CategoryQueries
    paymethods: PayMethodQueries
    expenses: ExpenseQueries
    incomes: IncomeQueries

    def __init__(self, session: Session) -> None: ...

    def save(self, entity: E) -> E:
        """add + flush de cualquier entidad financiera (crear o modificar).
        Es el mensaje save(...) de los diagramas 1.1 y 1.2.
        Lanza DuplicateError, ConstraintViolationError, ReferenceNotFoundError,
        StorageError."""

    def save_all(self, entities: Sequence[E]) -> list[E]:
        """Un solo flush. Ej.: Budget + sus CategoryBudget (BR-01)."""