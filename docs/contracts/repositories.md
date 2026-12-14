# UN-Budget Repositories — Method & Data Contracts

`repo = FinancialRegistryRepository(session)` · `users = UserRepository(session)` · IDs: `UUID` · Monetary amounts: `Decimal` (`NUMERIC(14, 2)` in COP) · Naming: `snake_case` methods/attributes, `PascalCase` classes (`docs/decisions/naming_convention.md`).

---

## `UserRepository` (`User Repository`)

| Method | Parameters | Returns |
| :--- | :--- | :--- |
| `get_by_id` | `user_id: UUID` | `User \| None` |
| `get_by_email` | `email: str` | `User \| None` |
| `exists_by_email` | `email: str` | `bool` |
| `save` | `user: User` | `User` |

---

## `FinancialRegistryRepository` (`Finance Repository`)

| Method | Parameters | Returns |
| :--- | :--- | :--- |
| `save` | `entity: T` | `T` (the persisted entity) |
| `save_all` | `entities: Sequence[T]` | `list[T]` |

### `repo.budgets` (used by `BudgetService`, `DefineBudget`, `ModifyBudget`, `RemoveBudget`)

| Method | Parameters | Returns |
| :--- | :--- | :--- |
| `get_by_id` | `budget_id: UUID, user_id: UUID, *, with_allocations: bool = False` | `Budget \| None` |
| `get_by_period` | `user_id: UUID, month: int, year: int` | `Budget \| None` |
| `list_by_user` | `user_id: UUID, *, year: int \| None = None` | `list[Budget]` |
| `delete` | `budget: Budget` | `None` |

### `repo.category_budgets` (used by `BudgetService`, `DefineBudget`, `ModifyBudget`, `BalanceManager`)

| Method | Parameters | Returns |
| :--- | :--- | :--- |
| `get_by_budget_and_category` | `budget_id: UUID, category_id: UUID` | `CategoryBudget \| None` |
| `list_by_budget` | `budget_id: UUID` | `list[CategoryBudget]` |
| `sum_allocated` | `budget_id: UUID` | `Decimal` |
| `delete` | `category_budget: CategoryBudget` | `None` |

### `repo.categories` (used by `BudgetRegister`, `AddCategory`, `ModifyCategory`, `RemoveCategory`)

| Method | Parameters | Returns |
| :--- | :--- | :--- |
| `get_by_id` | `category_id: UUID, user_id: UUID` | `Category \| None` |
| `get_by_name` | `user_id: UUID, name: str` | `Category \| None` |
| `list_by_user` | `user_id: UUID, *, category_type: CategoryType \| None = None, only_active: bool = True` | `list[Category]` |

### `repo.paymethods` (used by `Account & Payment Method Manager`)

> `RegisterExpense` and `ModifyExpense` do not query `repo.paymethods` directly: they validate the payment method through the Account & Payment Method Manager's `validate_paymethod(user_id, paymethod_id)` (Deliverable 01 §2.2, Deliverable 02 §2.3).

| Method | Parameters | Returns |
| :--- | :--- | :--- |
| `get_by_id` | `paymethod_id: UUID, user_id: UUID` | `PayMethod \| None` |
| `get_by_name` | `user_id: UUID, name: str` | `PayMethod \| None` |
| `list_by_user` | `user_id: UUID, *, only_active: bool = True, paymethod_type: PayMethodType \| None = None` | `list[PayMethod]` |

### `repo.expenses` (used by `RegisterExpense`, `ModifyExpense`, `RemoveExpense`, `BalanceManager`)

| Method | Parameters | Returns |
| :--- | :--- | :--- |
| `get_by_id` | `expense_id: UUID, user_id: UUID` | `Expense \| None` |
| `list_by_user` | `user_id: UUID, filters: ExpenseFilters, *, limit: int = 50, offset: int = 0` | `list[Expense]` |
| `count_by_user` | `user_id: UUID, filters: ExpenseFilters` | `int` |
| `sum_for_category` | `user_id: UUID, category_id: UUID, date_from: date, date_to: date` | `Decimal` |
| `sum_by_category` | `user_id: UUID, date_from: date, date_to: date` | `list[CategoryTotal]` |

### `repo.incomes` (used by `RegisterIncome`, `ProgramIncome`, `ModifyIncome`, `RemoveIncome`, `BalanceManager`)

| Method | Parameters | Returns |
| :--- | :--- | :--- |
| `get_by_id` | `income_id: UUID, user_id: UUID` | `Income \| None` |
| `list_by_user` | `user_id: UUID, filters: IncomeFilters, *, limit: int = 50, offset: int = 0` | `list[Income]` |
| `count_by_user` | `user_id: UUID, filters: IncomeFilters` | `int` |
| `sum_received` | `user_id: UUID, date_from: date, date_to: date` | `Decimal` |
| `sum_scheduled` | `user_id: UUID, date_from: date, date_to: date` | `Decimal` |

> **Clarification — income dates (effective date):** `list_by_user` and `count_by_user` order by, and filter `date_from`/`date_to` against, the income's effective date: `actual_date` when it was received, otherwise `expected_date` (`COALESCE(actual_date, expected_date)`). The sums keep their own dates: `sum_received` uses `actual_date` and `sum_scheduled` uses `expected_date`, so an income is never counted twice.

---

## Auxiliary Contract Types (Aligned with Deliverables 01 & 02)

* **Enums (`db_diagram.md` & Deliverable 02 §2.2):**
  * `CategoryType`: `"Need" | "Want" | "Saving/Debt"`
  * `PayMethodType`: `"Bank" | "Cash" | "Digital Wallet"`
  * `ExpenseState`: `"Active" | "Deleted"`
  * `IncomeState`: `"Scheduled" | "Received" | "Deleted"`
* **Filter & Summary DTOs:**
  * `ExpenseFilters`: `date_from: date | None`, `date_to: date | None`, `category_id: UUID | None`, `paymethod_id: UUID | None`, `record_state: ExpenseState = "Active"`
  * `IncomeFilters`: `date_from: date | None`, `date_to: date | None`, `record_state: IncomeState | None` (excludes `"Deleted"` by default)
  * `CategoryTotal`: `category_id: UUID`, `category_name: str`, `category_type: CategoryType`, `total_amount_cop: Decimal`
* **Service Action Outputs (`Deliverable 01 §3.2 & §3.4`, `Deliverable 02 §1.2 & §3`):**
  * `RegistrationResult`: `status: "Success" | "Rejected" | "Failed"`, `error: str | None`, `alert: str | None` (`"Overrun"` when `BalanceManager.verify_category_limit` detects an overrun), `entity: Any | None` (on `"Success"`, the persisted ORM entity, e.g. `Expense` or `Income`, with `id` and timestamps already populated after `save`; routers use it to build their response. `None` on `"Rejected"` / `"Failed"`)
  * `BudgetLimitStatus`: `is_overrun: bool`, `alert: str | None` (`"Overrun"` or `None`)

---

## Consumption Rules

1. **No direct commits in repositories:** Repository methods only execute `session.flush()`. Commit or rollback is handled by `get_db` at the end of the FastAPI request; always use that dependency.
2. **Not found returns `None`:** All `get_*` methods return `None` instead of raising an exception. Services/endpoints check for `None` and map to `404` or `RegistrationResult(status="Rejected", error="InvalidData", alert=None)`.
3. **Exception mapping for `save` / `save_all`:** `DuplicateError`, `ConstraintViolationError`, and `ReferenceNotFoundError` map to `RegistrationResult(status="Rejected", error="InvalidData", alert=None)`; `StorageError` maps to `RegistrationResult(status="Failed", error="StorageError", alert=None)` (or `RuntimeError` in `BudgetService.define_monthly_budget`). Read methods (`get_*`, `list_*`, `count_*`, `sum_*`, `exists_*`) raise only `StorageError`, when the database fails; services map it in the same way.
4. **Soft delete via state update + `save`:** `Expense` and `Income` use `record_state = "Deleted"`; `Category` and `PayMethod` use `is_active = False`. Only `budgets` and `category_budgets` expose `delete`.
5. **Always pass the authenticated `user_id`:** Every query filters by `user_id`; passing another user's ID returns `None` or an empty list (`Need-01`). The only exception is `repo.category_budgets`: its methods take the `budget_id` of a budget already obtained with `repo.budgets.get_by_id(budget_id, user_id)` or `repo.budgets.get_by_period(user_id, month, year)`, so ownership is checked through that budget. Never pass a `budget_id` that did not come from one of those calls.
6. **Lists and sums exclude deleted records by default:** Expense sums count only `record_state = "Active"`, and income sums count only `record_state = "Received"` (`sum_received`) or `record_state = "Scheduled"` (`sum_scheduled`).
