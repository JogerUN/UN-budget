# UN-Budget API & Pydantic Schemas — Router Contract

**Owner:** Joger Muñoz (Routers & API Contracts)  
**Consumers:** Kevin Flórez (Frontend — Astro) · **Providers:** David Sainea (Services — FastAPI) · **Persistence:** Samuel Benítez (`docs/contracts/repositories.md`)  
**Base Prefix:** `/api/v1` (proxied by Nginx from `/api` → `http://backend:8000`)  
**Conventions:** `snake_case` JSON fields & query params · `PascalCase` Pydantic schemas · `UUID` IDs · `Decimal` (`NUMERIC(14, 2)`) COP amounts · ISO 8601 `date` (`YYYY-MM-DD`) and `datetime`.

---

## Global Rules (For Frontend & Services)

1. **Authentication (`user_id` never comes from request body):** Protected routes extract `current_user_id: UUID` from the auth dependency (`Depends(get_current_user)`). Missing/invalid credentials return `401 Unauthorized`.
2. **Validation Errors (`422` vs `400`):**
   * Malformed JSON, wrong types, or violated Pydantic field constraints (`amount_cop <= 0`, `month < 1` or `> 12`) automatically return `422 Unprocessable Entity`.
   * Business-rule rejections (`InvalidData`, inactive/foreign `category_id` or `paymethod_id`, empty allocations) return `400 Bad Request` (or `409 Conflict` for duplicates).
3. **Standard Error Body:**
   ```json
   { "detail": "Human-readable error message" }
   ```
4. **Pagination:** List endpoints accept `limit: int = 50` (1–100) and `offset: int = 0` (>= 0) and return `{ "items": [...], "total": int, "limit": int, "offset": int }`.

---

## 1. Auth (`src/backend/app/api/v1/endpoints/auth.py` · `schemas/auth.py`)

| Method & Path | Auth | Request (Body) | Success Response | Error Codes |
| :--- | :---: | :--- | :--- | :--- |
| `POST /api/v1/auth/register` | No | `UserCreate` | `201 Created` → `UserRead` | `409` (email already exists), `422` |
| `POST /api/v1/auth/login` | No | `LoginRequest` | `200 OK` → `TokenResponse` | `401` (invalid credentials), `422` |
| `GET /api/v1/auth/me` | Yes | — | `200 OK` → `UserRead` | `401` |

### Schemas (`schemas/auth.py`)
* **`UserCreate`:** `first_name: str (min=1)`, `last_name: str (min=1)`, `email: EmailStr`, `password: str (min=8)`
* **`LoginRequest`:** `email: EmailStr`, `password: str`
* **`UserRead`:** `id: UUID`, `first_name: str`, `last_name: str`, `email: EmailStr`, `registration_date: datetime`
* **`TokenResponse`:** `access_token: str`, `token_type: Literal["bearer"] = "bearer"`

---

## 2. Budgets (`src/backend/app/api/v1/endpoints/budgets.py` · `schemas/budget.py`)

> **Rules (`REQ-01`, `BR-01`, `BR-06`):** One budget per `(user_id, month, year)`, currency is always `"COP"`, and `allocations` must contain at least 1 category (`min_length=1`).

| Method & Path | Auth | Request (Params / Body) | Success Response | Error Codes |
| :--- | :---: | :--- | :--- | :--- |
| `POST /api/v1/budgets` | Yes | Body: `BudgetDefineRequest` | `201 Created` → `BudgetRead` | `400` (invalid category), `409` (budget already exists for month/year), `422`, `503` |
| `GET /api/v1/budgets` | Yes | Query: `year: int \| None = None` | `200 OK` → `list[BudgetSummaryRead]` | `401`, `422` |
| `GET /api/v1/budgets/period` | Yes | Query: `month: int (1..12)`, `year: int` | `200 OK` → `BudgetRead` | `404` (not found), `422` |
| `GET /api/v1/budgets/{budget_id}` | Yes | Path: `budget_id: UUID` | `200 OK` → `BudgetRead` | `404` |
| `PATCH /api/v1/budgets/{budget_id}` | Yes | Path: `budget_id: UUID`, Body: `BudgetUpdateRequest` | `200 OK` → `BudgetRead` | `400`, `404`, `422`, `503` |
| `DELETE /api/v1/budgets/{budget_id}` | Yes | Path: `budget_id: UUID` | `204 No Content` | `404` |

### Schemas (`schemas/budget.py`)
* **`CategoryAllocationInput`:** `category_id: UUID`, `allocated_amount: Decimal (ge=0, max_digits=14, decimal_places=2)`
* **`BudgetDefineRequest`:** `month: int (ge=1, le=12)`, `year: int (ge=2000, le=2100)`, `allocations: list[CategoryAllocationInput] (min_length=1)`
* **`BudgetUpdateRequest`:** `allocations: list[CategoryAllocationInput] (min_length=1)`
* **`CategoryBudgetRead`:** `id: UUID`, `category_id: UUID`, `category_name: str`, `category_type: CategoryType`, `allocated_amount: Decimal`
* **`BudgetSummaryRead`:** `id: UUID`, `month: int`, `year: int`, `currency: Literal["COP"]`, `total_budgeted: Decimal`, `created_at: datetime`
* **`BudgetRead`:** `BudgetSummaryRead` + `allocations: list[CategoryBudgetRead]`

---

## 3. Categories (`src/backend/app/api/v1/endpoints/categories.py` · `schemas/category.py`)

> **Rules (`BR-04`, `BR-05`):** Default categories are copied per user on registration (`is_custom = False`). Only custom categories can be deactivated (`is_active = False`) via `DELETE`.

| Method & Path | Auth | Request (Params / Body) | Success Response | Error Codes |
| :--- | :---: | :--- | :--- | :--- |
| `GET /api/v1/categories` | Yes | Query: `category_type: CategoryType \| None = None`, `only_active: bool = True` | `200 OK` → `list[CategoryRead]` | `401`, `422` |
| `POST /api/v1/categories` | Yes | Body: `CategoryCreate` | `201 Created` → `CategoryRead` | `409` (active category with same name exists), `422` |
| `PATCH /api/v1/categories/{category_id}` | Yes | Path: `category_id: UUID`, Body: `CategoryUpdate` | `200 OK` → `CategoryRead` | `404`, `409`, `422` |
| `DELETE /api/v1/categories/{category_id}` | Yes | Path: `category_id: UUID` | `204 No Content` | `400` (cannot delete default category), `404` |

### Schemas (`schemas/category.py`)
* **`CategoryType`:** `Literal["Need", "Want", "Saving/Debt"]`
* **`CategoryCreate`:** `name: str (min_length=1, max_length=100)`, `type: CategoryType`
* **`CategoryUpdate`:** `name: str | None = None`, `type: CategoryType | None = None`
* **`CategoryRead`:** `id: UUID`, `name: str`, `type: CategoryType`, `is_custom: bool`, `is_active: bool`

---

## 4. Payment Methods (`src/backend/app/api/v1/endpoints/paymethods.py` · `schemas/paymethod.py`)

> **Rules (`REQ-05`, `REQ-11`):** Payment methods are never hard-deleted; `DELETE` sets `is_active = False`.

| Method & Path | Auth | Request (Params / Body) | Success Response | Error Codes |
| :--- | :---: | :--- | :--- | :--- |
| `GET /api/v1/paymethods` | Yes | Query: `paymethod_type: PayMethodType \| None = None`, `only_active: bool = True` | `200 OK` → `list[PayMethodRead]` | `401`, `422` |
| `POST /api/v1/paymethods` | Yes | Body: `PayMethodCreate` | `201 Created` → `PayMethodRead` | `409` (duplicate name for user), `422` |
| `PATCH /api/v1/paymethods/{paymethod_id}` | Yes | Path: `paymethod_id: UUID`, Body: `PayMethodUpdate` | `200 OK` → `PayMethodRead` | `404`, `409`, `422` |
| `DELETE /api/v1/paymethods/{paymethod_id}` | Yes | Path: `paymethod_id: UUID` | `204 No Content` | `404` |

### Schemas (`schemas/paymethod.py`)
* **`PayMethodType`:** `Literal["Bank", "Cash", "Digital Wallet"]`
* **`PayMethodCreate`:** `name: str (min_length=1, max_length=100)`, `type: PayMethodType`
* **`PayMethodUpdate`:** `name: str | None = None`, `type: PayMethodType | None = None`, `is_active: bool | None = None`
* **`PayMethodRead`:** `id: UUID`, `name: str`, `type: PayMethodType`, `is_active: bool`

---

## 5. Expenses (`src/backend/app/api/v1/endpoints/expenses.py` · `schemas/expense.py`)

> **Rules (`REQ-02`, `BR-02`, `REQ-11`):** `category_id` and `paymethod_id` must belong to `user_id` and have `is_active = True`. `expense_type` is **not** sent by the client; it is derived from `Category.type`. Overrunning a category budget returns `alert: "Overrun"` without blocking the `201 Created` response. `DELETE` sets `record_state = "Deleted"`.

| Method & Path | Auth | Request (Params / Body) | Success Response | Error Codes |
| :--- | :---: | :--- | :--- | :--- |
| `POST /api/v1/expenses` | Yes | Body: `ExpenseCreate` | `201 Created` → `ExpenseRegistrationResponse` | `400` (`InvalidData`), `422`, `503` (`StorageError`) |
| `GET /api/v1/expenses` | Yes | Query: `date_from: date \| None`, `date_to: date \| None`, `category_id: UUID \| None`, `paymethod_id: UUID \| None`, `limit: int = 50`, `offset: int = 0` | `200 OK` → `ExpenseListResponse` | `401`, `422` |
| `GET /api/v1/expenses/{expense_id}` | Yes | Path: `expense_id: UUID` | `200 OK` → `ExpenseRead` | `404` |
| `PATCH /api/v1/expenses/{expense_id}` | Yes | Path: `expense_id: UUID`, Body: `ExpenseUpdate` | `200 OK` → `ExpenseRegistrationResponse` | `400`, `404`, `422`, `503` |
| `DELETE /api/v1/expenses/{expense_id}` | Yes | Path: `expense_id: UUID` | `204 No Content` | `404`, `503` |

### Schemas (`schemas/expense.py`)
* **`ExpenseCreate`:** `category_id: UUID`, `paymethod_id: UUID`, `amount_cop: Decimal (gt=0, max_digits=14, decimal_places=2)`, `date: date`
* **`ExpenseUpdate`:** `category_id: UUID | None = None`, `paymethod_id: UUID | None = None`, `amount_cop: Decimal | None (gt=0, max_digits=14, decimal_places=2) = None`, `date: date | None = None`
* **`ExpenseRead`:** `id: UUID`, `category_id: UUID`, `paymethod_id: UUID`, `amount_cop: Decimal`, `date: date`, `record_state: Literal["Active", "Deleted"]`, `created_at: datetime`, `updated_at: datetime`
* **`ExpenseRegistrationResponse`:** `status: Literal["Success", "Rejected", "Failed"]`, `error: str | None = None`, `alert: Literal["Overrun"] | None = None`, `expense: ExpenseRead | None = None`
* **`ExpenseListResponse`:** `items: list[ExpenseRead]`, `total: int`, `limit: int`, `offset: int`

---

## 6. Incomes (`src/backend/app/api/v1/endpoints/incomes.py` · `schemas/income.py`)

> **Rules (`REQ-03`, `BR-03`, `REQ-11`):** `amount_cop > 0`. If `actual_date` is omitted, `RegisterIncome`/`ProgramIncome` saves `record_state = "Scheduled"` with `expected_date`; if `actual_date` is provided, it saves `record_state = "Received"`. `DELETE` sets `record_state = "Deleted"`.

| Method & Path | Auth | Request (Params / Body) | Success Response | Error Codes |
| :--- | :---: | :--- | :--- | :--- |
| `POST /api/v1/incomes` | Yes | Body: `IncomeCreate` | `201 Created` → `IncomeRegistrationResponse` | `400` (`InvalidData`), `422`, `503` (`StorageError`) |
| `GET /api/v1/incomes` | Yes | Query: `date_from: date \| None`, `date_to: date \| None`, `record_state: IncomeState \| None`, `limit: int = 50`, `offset: int = 0` | `200 OK` → `IncomeListResponse` | `401`, `422` |
| `GET /api/v1/incomes/{income_id}` | Yes | Path: `income_id: UUID` | `200 OK` → `IncomeRead` | `404` |
| `PATCH /api/v1/incomes/{income_id}` | Yes | Path: `income_id: UUID`, Body: `IncomeUpdate` | `200 OK` → `IncomeRegistrationResponse` | `400`, `404`, `422`, `503` |
| `DELETE /api/v1/incomes/{income_id}` | Yes | Path: `income_id: UUID` | `204 No Content` | `404`, `503` |

### Schemas (`schemas/income.py`)
* **`IncomeState`:** `Literal["Scheduled", "Received", "Deleted"]`
* **`IncomeCreate`:** `source: str (min_length=1, max_length=150)`, `amount_cop: Decimal (gt=0, max_digits=14, decimal_places=2)`, `expected_date: date`, `actual_date: date | None = None`
* **`IncomeUpdate`:** `source: str | None = None`, `amount_cop: Decimal | None (gt=0, max_digits=14, decimal_places=2) = None`, `expected_date: date | None = None`, `actual_date: date | None = None`, `record_state: Literal["Scheduled", "Received"] | None = None`
* **`IncomeRead`:** `id: UUID`, `source: str`, `amount_cop: Decimal`, `expected_date: date`, `actual_date: date | None`, `record_state: IncomeState`, `created_at: datetime`, `updated_at: datetime`
* **`IncomeRegistrationResponse`:** `status: Literal["Success", "Rejected", "Failed"]`, `error: str | None = None`, `alert: str | None = None`, `income: IncomeRead | None = None`
* **`IncomeListResponse`:** `items: list[IncomeRead]`, `total: int`, `limit: int`, `offset: int`

---

## 7. Balances & Dashboard Metrics (`src/backend/app/api/v1/endpoints/balances.py` · `schemas/balance.py`)

> **Rules (`ADR-0006`, `REQ-06`):** Balances are computed on demand by `BalanceManager` and never persisted. `Dashboard UI` consumes this endpoint exclusively.

| Method & Path | Auth | Request (Params / Body) | Success Response | Error Codes |
| :--- | :---: | :--- | :--- | :--- |
| `GET /api/v1/balances/monthly` | Yes | Query: `month: int (1..12)`, `year: int` | `200 OK` → `MonthlyBalanceResponse` | `401`, `422` |

### Schemas (`schemas/balance.py`)
* **`CategoryBalanceItem`:** `category_id: UUID`, `category_name: str`, `category_type: CategoryType`, `allocated_cop: Decimal`, `spent_cop: Decimal`, `remaining_cop: Decimal`, `is_overrun: bool`
* **`MonthlyBalanceResponse`:** `month: int`, `year: int`, `currency: Literal["COP"] = "COP"`, `total_budgeted_cop: Decimal`, `total_spent_cop: Decimal`, `total_received_income_cop: Decimal`, `total_scheduled_income_cop: Decimal`, `net_balance_cop: Decimal`, `categories: list[CategoryBalanceItem]`

---

## 8. Router ↔ Service Mapping (Closes David's Open Decisions §8)

| Router Endpoint Group | Service Class / Entry Point (`services/`) | Service Outcome → HTTP Status |
| :--- | :--- | :--- |
| `budgets` | `BudgetService` (`define_monthly_budget`, `get_budget`, `ModifyBudget`, `RemoveBudget`) | `Budget` → `200`/`201` · `None` → `404` · Duplicate period → `409` · `ValueError` → `400` · `RuntimeError` → `503` |
| `categories` | `BudgetRegister` (`get_categories`, `AddCategory`, `ModifyCategory`, `RemoveCategory`) | `Category` → `200`/`201` · `None` → `404` · Duplicate active name → `409` · Default category delete → `400` |
| `paymethods` | `PayMethodService` (create, list, update, deactivate) | `PayMethod` → `200`/`201` · `None` → `404` · Duplicate name → `409` |
| `expenses` | `RegisterExpense.register_expense(data: ExpenseCreate, user_id: UUID)`<br>`ModifyExpense.modify_expense(expense_id: UUID, data: ExpenseUpdate, user_id: UUID)`<br>`RemoveExpense.remove_expense(expense_id: UUID, user_id: UUID)` | `status="Success"` → `201` (`POST`) / `200` (`PATCH`) / `204` (`DELETE`)<br>`status="Rejected"` (`InvalidData`) → `400` (or `404` if `expense_id` not found)<br>`status="Failed"` (`StorageError`) → `503` |
| `incomes` | `RegisterIncome.register_income(data: IncomeCreate, user_id: UUID)` *(when `actual_date` is set)*<br>`ProgramIncome.program_income(data: IncomeCreate, user_id: UUID)` *(when `actual_date` is `None`)*<br>`ModifyIncome.modify_income(income_id: UUID, data: IncomeUpdate, user_id: UUID)`<br>`RemoveIncome.remove_income(income_id: UUID, user_id: UUID)` | `status="Success"` → `201` (`POST`) / `200` (`PATCH`) / `204` (`DELETE`)<br>`status="Rejected"` (`InvalidData`) → `400` (or `404` if `income_id` not found)<br>`status="Failed"` (`StorageError`) → `503` |
| `balances` | `BalanceManager` (`get_monthly_balance`, `verify_category_limit`) | `MonthlyBalanceResponse` → `200` |

> **Resolution of Open Decisions (`Transaction Manager B.txt` §8):**
> 1. **Update DTOs (`ModifyExpense` / `ModifyIncome`):** Partial updates (`PATCH`) via `ExpenseUpdate` / `IncomeUpdate` where only non-`None` fields are applied.
> 2. **Delete parameters (`RemoveExpense` / `RemoveIncome`):** `(expense_id: UUID, user_id: UUID)` / `(income_id: UUID, user_id: UUID)`; repeated deletion of an already-deleted record returns `Rejected / InvalidData` (`404`).
> 3. **Income registration vs scheduling:** `POST /api/v1/incomes` routes to `RegisterIncome` when `actual_date` is provided (`record_state = "Received"`), and to `ProgramIncome` when `actual_date` is `None` (`record_state = "Scheduled"`).
> 4. **List queries:** Exposed via `GET /api/v1/expenses` and `GET /api/v1/incomes` with `date_from`, `date_to`, `limit`, `offset` (plus `category_id`, `paymethod_id` for expenses and `record_state` for incomes).

---

## 9. Frontend Alignment Notes (`TransactionForm.astro`)

Review of Kevin's `docs/contracts/TransactionForm.astro` against this contract and `db_diagram.md`:

* **Aligned:**
  * `amount_cop` (`> 0`, integer/decimal COP), `category_id`, `paymethod_id` match `ExpenseCreate`.
  * Dropdowns map cleanly to `GET /api/v1/categories?only_active=true` and `GET /api/v1/paymethods?only_active=true`.
  * `#overrun-alert` maps directly to `ExpenseRegistrationResponse.alert == "Overrun"` on `201 Created`.
* **Adjustments Required in `TransactionForm.astro` (for Kevin):**
  1. **`description` field:** Neither `EXPENSE` nor `INCOME` in `db_diagram.md` or `Transaction Manager B.txt` stores a `description` column. Unless `description` is added to the DB schema, this field will not be persisted by `POST /api/v1/expenses`.
  2. **When `tx-type="income"` is selected:** `POST /api/v1/incomes` does **not** accept `category_id` or `paymethod_id`; it requires `source` (string) and `expected_date` (plus optional `actual_date` for received vs scheduled income per `BR-03`). The form JS should toggle those fields when switching between `expense` and `income`.
