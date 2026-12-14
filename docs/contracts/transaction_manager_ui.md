# UN-Budget — Transaction Manager UI & Frontend Client Contract

**Owner:** Frontend UI — Transaction Manager (Miguel Guativa) (`TransactionForm.astro`, `TransactionList.astro`, `transactions.astro`, `transactions-mock.js`)  
**Consumer / Provider:** Frontend API Client (Kevin Florez) (`src/frontend/src/scripts/transactions-api.js`)  
**Related documents:**
- `docs/contracts/api_endpoints.md` (sections: §3, §4, §5, §6, §9)
- `docs/01_Architectural_and_Detailed_Design.md`
- `docs/02_Interaction_and_Data_Design.md`
- `docs/decisions/naming_convention.md`

**Base Client Module:** `src/frontend/src/scripts/transactions-api.js` (consumes `/api/v1/...` via Nginx reverse proxy)  
**Standalone UI Mock Module:** `src/frontend/src/scripts/transactions-mock.js` (temporary in-memory provider used exclusively for `UB-08` UI verification)  
**Conventions:** `PascalCase.astro` (components) · `kebab-case.astro` (pages) · `kebab-case.js` (scripts) · `camelCase` (JS functions/variables) · `snake_case` (API JSON fields) · `UUID` strings · `COP` monetary values.

---

## 1. Purpose

This document defines the public interface between the **Transaction Manager UI** (Astro components and page controller) and the **Frontend Data Provider** (`transactions-mock.js` during standalone UI development, replaced by `transactions-api.js` upon backend integration).

Its purpose is to decouple visual rendering and DOM handling from HTTP communication, allowing UI development (`UB-08`) and API client implementation to proceed in parallel without file ownership overlap while staying strictly aligned with `docs/contracts/api_endpoints.md`.

## 2. Global Rules (For UI & Frontend API Client)

1. **Relative Paths & Auth:** `transactions-api.js` always calls relative paths under `/api/v1` and attaches the `Authorization: Bearer <token>` header when a user session is active. UI components never call `fetch` directly.
2. **Normalized Success Results:** Mutation functions (`create*`, `update*`, `delete*`) resolve to a standardized result object `{ ok: true, isOverrun: boolean, alertMessage: string | null, item?: object }` so the UI never inspects raw HTTP status codes.
3. **Business Warning (`Overrun` — `RN-02`):** When `POST /api/v1/expenses` or `PATCH /api/v1/expenses/{id}` returns `201`/`200` with `alert: "Overrun"`, the client resolves with `isOverrun: true` instead of throwing an error. The UI displays a non-blocking warning banner while keeping the transaction registered.
4. **Error Propagation:** On `400 Bad Request`, `422 Unprocessable Entity`, `404 Not Found`, or `503 Service Unavailable`, the provider throws an `Error` with a user-readable `message` extracted from `{ "detail": "..." }` so the UI can catch and render it inside `#form-error-alert`.
5. **Unauthorized Redirect (`401`):** On `401 Unauthorized`, `transactions-api.js` clears invalid session state and redirects to `/login`.
6. **Module Scope (`transactions-mock.js` vs. `transactions-api.js` vs. `api-client.js`):** While `src/frontend/src/scripts/api-client.js` serves as the base HTTP helper introduced in the Walking Skeleton, transaction-specific endpoints (`/api/v1/expenses`, `/api/v1/incomes`, `/api/v1/categories`, `/api/v1/paymethods`) are isolated in `src/frontend/src/scripts/transactions-api.js` (owned by Kevin Florez). During standalone UI verification (`UB-08`), `transactions.astro` consumes `src/frontend/src/scripts/transactions-mock.js`, which implements this exact contract in memory with zero backend dependencies.

---

## 3. Reference Data Functions (Data Provider Interface)

| Function | Upstream Endpoint | Parameters | Returns (`Promise<...>`) |
| :--- | :--- | :--- | :--- |
| `getActiveCategories()` | `GET /api/v1/categories?only_active=true` | None | `Array<CategoryOption>` |
| `getActivePayMethods()` | `GET /api/v1/paymethods?only_active=true` | None | `Array<PayMethodOption>` |

### Data Shapes
- **`CategoryOption`:** `{ id: string, name: string, type: "Need" | "Want" | "Saving/Debt" }`
- **`PayMethodOption`:** `{ id: string, name: string, type: "Bank" | "Cash" | "Digital Wallet" }`

---

## 4. Expense Operations (`EXPENSE` — Data Provider Interface)

> **Alignment (`api_endpoints.md` §5 & §9):** `expense_type` and `description` are never sent by the UI. `expense_type` is derived on the backend from `Category.type`.

| Function | Upstream Endpoint | Input Parameters (from UI) | Returns (`Promise<...>`) |
| :--- | :--- | :--- | :--- |
| `listExpenses(filters?)` | `GET /api/v1/expenses` | `filters?: ExpenseQueryFilters` | `{ items: Array<ExpenseItem>, total: number, limit: number, offset: number }` |
| `createExpense(payload)` | `POST /api/v1/expenses` | `payload: ExpenseInput` | `MutationResult<ExpenseItem>` |
| `updateExpense(expenseId, patch)` | `PATCH /api/v1/expenses/{expense_id}` | `expenseId: string`, `patch: Partial<ExpenseInput>` | `MutationResult<ExpenseItem>` |
| `deleteExpense(expenseId)` | `DELETE /api/v1/expenses/{expense_id}` | `expenseId: string` | `{ ok: true }` |

### Data Shapes
- **`ExpenseQueryFilters`:** `{ date_from?: string, date_to?: string, category_id?: string, paymethod_id?: string, limit?: number, offset?: number }`
- **`ExpenseInput`:** `{ category_id: string, paymethod_id: string, amount_cop: number | string, date: string }` (`date` in `YYYY-MM-DD`, `amount_cop > 0`)
- **`ExpenseItem`:** `{ id: string, category_id: string, paymethod_id: string, amount_cop: string | number, date: string, record_state: "Active" | "Deleted", created_at: string, updated_at: string }`
- **`MutationResult<T>`:** `{ ok: true, isOverrun: boolean, alertMessage: string | null, item: T }`

---

## 5. Income Operations (`INCOME` — Data Provider Interface)

> **Alignment (`api_endpoints.md` §6 & §9):** Incomes do not use `category_id` or `paymethod_id`. Omitting `actual_date` registers the income as `"Scheduled"`; providing `actual_date` registers it as `"Received"`.

| Function | Upstream Endpoint | Input Parameters (from UI) | Returns (`Promise<...>`) |
| :--- | :--- | :--- | :--- |
| `listIncomes(filters?)` | `GET /api/v1/incomes` | `filters?: IncomeQueryFilters` | `{ items: Array<IncomeItem>, total: number, limit: number, offset: number }` |
| `createIncome(payload)` | `POST /api/v1/incomes` | `payload: IncomeInput` | `MutationResult<IncomeItem>` |
| `updateIncome(incomeId, patch)` | `PATCH /api/v1/incomes/{income_id}` | `incomeId: string`, `patch: Partial<IncomeUpdateInput>` | `MutationResult<IncomeItem>` |
| `deleteIncome(incomeId)` | `DELETE /api/v1/incomes/{income_id}` | `incomeId: string` | `{ ok: true }` |

### Data Shapes
- **`IncomeQueryFilters`:** `{ date_from?: string, date_to?: string, record_state?: "Scheduled" | "Received", limit?: number, offset?: number }`
- **`IncomeInput`:** `{ source: string, amount_cop: number | string, expected_date: string, actual_date?: string | null }`
- **`IncomeUpdateInput`:** `IncomeInput & { record_state?: "Scheduled" | "Received" }`
- **`IncomeItem`:** `{ id: string, source: string, amount_cop: string | number, expected_date: string, actual_date: string | null, record_state: "Scheduled" | "Received" | "Deleted", created_at: string, updated_at: string }`

---

## 6. UI Component & DOM Contract

### 6.1 `TransactionForm.astro` (`src/frontend/src/components/TransactionForm.astro`)

| Element ID | Type / Role | Behavior & Mapping |
| :--- | :--- | :--- |
| `#transaction-form` | `<form>` | Intercepted on `submit` by `transactions.astro` controller. |
| `#type-expense` / `#type-income` | Radio inputs (`tx-type`) | Switches active input groups between Expense and Income modes. |
| `#tx-amount` | `<input type="number">` | Maps to `amount_cop` (`> 0`, COP). Required in both modes. |
| `#tx-date` | `<input type="date">` | Maps to `date` in Expense mode, or `expected_date` in Income mode. |
| `#tx-category` | `<select>` | Visible/required only in Expense mode; populated by `getActiveCategories()`. |
| `#tx-paymethod` | `<select>` | Visible/required only in Expense mode; populated by `getActivePayMethods()`. |
| `#tx-source` | `<input type="text">` | Visible/required only in Income mode (`maxlength="150"`); maps to `source`. |
| `#tx-actual-date` | `<input type="date">` | Visible/optional only in Income mode; maps to `actual_date` (`null` if empty). |
| `#overrun-alert` | Bootstrap `alert-warning` | Shown when `result.isOverrun === true`; dismissible via `#btn-close-overrun`. |
| `#form-error-alert` | Bootstrap `alert-danger` | Displays client validation errors or `error.message` thrown by the data provider. |

### 6.2 `TransactionList.astro` (`src/frontend/src/components/TransactionList.astro`)

- Renders unified or tabbed lists of expenses and incomes resolved from `listExpenses()` and `listIncomes()`.
- Resolves `category_id` and `paymethod_id` to display names using the lookup maps loaded from `getActiveCategories()` and `getActivePayMethods()`.
- Formats all `amount_cop` values in Colombian Pesos (`$ 45.000 COP`).
- Exposes row action buttons with `data-action="delete-expense" | "delete-income"` and `data-id="<uuid>"` delegated to the page controller.

---

## 7. Standalone UI Mock & Integration Handoff (`UB-08`)

1. **Standalone UI Verification (`transactions-mock.js`):** During `UB-08`, `src/frontend/src/scripts/transactions-mock.js` provides an in-memory mock implementation preserving the exact function signatures, thrown `Error` behavior, and return shapes (`MutationResult<T>`, `{ items, total, limit, offset }`) defined in §3, §4, and §5 so the UI can be verified end-to-end in the browser without backend dependencies.
2. **Integration Cutover (`transactions-api.js`):** Once Kevin Florez completes `src/frontend/src/scripts/transactions-api.js` against `api_endpoints.md`, integration requires only switching the module import path in `transactions.astro` from `../scripts/transactions-mock.js` to `../scripts/transactions-api.js`.
