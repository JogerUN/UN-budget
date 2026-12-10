# Review of `guia-sugerida.txt` & Repository Contract Alignment

**Date:** December 1, 2026  
**Reviewed Against:**

* `docs/01_Architectural_and_Detailed_Design.md`
* `docs/02_Interaction_and_Data_Design.md`
* `docs/db_diagram.md`
* `docs/decisions/naming_convention.md`
* `docs/contracts/repositories.md`

---

## 1. Executive Summary

All core architectural, data-model, and repository contract decisions from `docs/contracts/guia-sugerida.txt` (30/11/2026) have been **fully verified and applied** across Deliverables 01 and 02, `db_diagram.md`, and `docs/contracts/repositories.md`, strictly preserving `docs/decisions/naming_convention.md` (`PascalCase` for classes, `snake_case` for backend methods/attributes/variables, `SCREAMING_SNAKE_CASE` for constants).

Where earlier passes had `❌ Not Done` or `⚠️ Partial` gaps, every single one has now been resolved and cross-checked.

---

## 2. Deliverable 01 (`01_Architectural_and_Detailed_Design.md`) — Verification Matrix

| Guide Item | Final Status | Implementation Details (with `naming_convention.md`) |
| :--- | :--- | :--- |
| **§3.2 Transaction Management: `amountCOP` → `Decimal`** | ✅ **Done** | Typed as `amount_cop: Decimal` on both `Expense` and `Income`. |
| **§3.2 Transaction Management: Income actions return `RegistrationResult`** | ✅ **Done** | `RegisterIncome`, `ProgramIncome`, `ModifyIncome`, `RemoveIncome` return `RegistrationResult` (`status: ENUM[Success, Rejected, Failed]`, `error: String \| None`, `alert: String \| None`). |
| **§3.2 Transaction Management: `ModifyIncome --> Income : modify`** | ✅ **Done** | Updated to `: modifies`. |
| **§3.2 Budget Management: `Double` → `Decimal` (5 places)** | ✅ **Done** | `add_or_update_category_limit`, `get_total_budgeted`, and `CategoryBudget` all use `Decimal`. |
| **§3.2 Budget Management: Add `isActive: Boolean` to `Category`** | ✅ **Done** | *(Applied after initial review)* Added `-is_active: Boolean` and non-null `-user_id: UUID` to `Category` in both §3.2 Class Diagrams. |
| **§3.2 Budget Management: `CategoryBudget --> Categoria` → `Category`** | ✅ **Done** | Fixed orphan `Categoria` node to `Category`. |
| **§3.3 `Category` (shared entity & `category.type`)** | ✅ **Done** | *(Applied after initial review)* Documented `is_custom`, `is_active`, per-user default copy (`is_custom = false`), and that `Expense` derives its type from `Category.type`. |
| **§3.3 `RemoveCategory`: soft deactivation (`is_active = false`)** | ✅ **Done** | *(Applied after initial review)* Updated to logical deactivation (`is_active = false`); hidden from future expenses/budgets while historical expenses retain it. |
| **§3.4 Pseudocode: English + `RegistrationResult`** | ✅ **Done** | `RegisterExpense.register_expense(expense: Expense): RegistrationResult` checks required fields, `amount_cop > 0`, active ownership of `category_id` & `paymethod_id`, handles `save` exceptions (`Rejected` / `Failed`), and calls `BalanceManager.verify_category_limit`. |
| **§5 Decision B: English names + `RegistrationResult`** | ✅ **Done** | All class names in English (`RegisterExpense`, `ModifyExpense`, `RemoveExpense`, `RegisterIncome`, `ProgramIncome`, `ModifyIncome`, `RemoveIncome`, `Expense`, `Income`, `ExpenseManager`, `IncomeManager`) and returning `RegistrationResult`. |
| **§6 Traceability (`REQ-01`, `REQ-02`, `REQ-03`): English names** | ✅ **Done** | All rows populated with canonical English class names. |

---

## 3. Deliverable 02 (`02_Interaction_and_Data_Design.md` & `db_diagram.md`) — Verification Matrix

| Guide Item | Final Status | Implementation Details |
| :--- | :--- | :--- |
| **§1.1 Sequence Diagram: `define_budget(budget_instance, allocations)` → `category_budgets` & `save_all`** | ✅ **Done** | *(Applied after initial review)* `DefineBudget.define_budget(budget_instance, allocations)` returns `category_budgets`, followed by `Repo.save_all([budget_instance, *category_budgets])` in one flush (`BR-01`), with `RuntimeError` covering action and storage errors. |
| **§1.2 Sequence Diagram & Table: Remove `expenseType`, English labels, `RegisterExpense.register_expense`** | ✅ **Done** | Native Mermaid sequence diagram with `register_expense(expense)`, `StorageError` mapping, balanced `activate`/`deactivate` lifelines, and no `expense_type` duplication. |
| **§2.2 ER Model & Table: `NUMERIC(14, 2)`, `is_custom`, `is_active`, partial index, `PAYMETHOD` rules** | ✅ **Done** | *(Applied after initial review)* Added `NUMERIC(14, 2)` precision, `CATEGORY.is_active`, `NOT NULL` `CATEGORY.user_id`, partial unique index `UNIQUE (user_id, name) WHERE is_active`, `UNIQUE (budget_id, category_id)`, `UNIQUE (user_id, month, year)`, and `PAYMETHOD` soft-deactivation (`is_active = false`). |
| **§2.4 `REQ-01` & `BR-03`: Remove `*(proposed)*` tags** | ✅ **Done** | Removed. |
| **§2.4 `BR-04` & `REQ-11`: Default copy, `is_active = false` soft-delete** | ✅ **Done** | *(Applied after initial review)* Updated `BR-04` (per-user defaults, `RemoveCategory` custom-only soft-delete, partial index) and `REQ-11` (categories & payment methods deactivated via `is_active = false`). |
| **§2.4 New row after `BR-03`: Income `> 0`** | ✅ **Done** | *(Applied after initial review)* Added rule row: `RegisterIncome` / `ProgramIncome` return `Rejected` / `InvalidData` and DB enforces `CHECK (amount_cop > 0)`. |
| **§3 Interface Contract (`RegisterExpense`): Active category/paymethod precondition** | ✅ **Done** | *(Applied after initial review)* Explicitly requires `category_id` and `paymethod_id` to exist, belong to `user_id`, and have `is_active = true`. |
| **§4 Cross-Consistency & `"Changes to Deliverable 1"` subsection** | ✅ **Done** | *(Applied after initial review)* Added `"Changes to Deliverable 1 (30/11/2026)"` summary table. |
| **§5 Open Questions: Mark 3 questions Resolved** | ✅ **Done** | *(Applied after initial review)* Added `"Resolved (30/11/2026)"` table; kept `"How should a user account deletion be handled?"` open. |

---

## 4. Equivalent Naming Mapping (`naming_convention.md` vs `guia-sugerida.txt`)

Per `docs/decisions/naming_convention.md`, backend classes use `PascalCase` and backend methods/attributes/variables use `snake_case`:

| Concept | `guia-sugerida.txt` | Canonical (`naming_convention.md`) | Same Behavior? |
| :--- | :--- | :--- | :--- |
| Register Expense method | `RegisterExpense.registerExpense(expense)` | `RegisterExpense.register_expense(expense)` | ✅ Yes |
| Expense amount | `amountCOP: Decimal` | `amount_cop: Decimal` | ✅ Yes |
| Record state | `recordState` | `record_state` | ✅ Yes |
| Creation / update timestamps | `creationDate` / `lastModifiedDate` | `created_at` / `updated_at` | ✅ Yes |
| Category custom/active flags | `isCustom`, `isActive` | `is_custom`, `is_active` | ✅ Yes |
| Paymethod entity class | `PayMethod` | `PayMethod` (class) / `PAYMETHOD` (SQL table) | ✅ Yes |

---

## 5. Summary of Adjustments Made to `docs/contracts/repositories.md`

To make `docs/contracts/repositories.md` ready for immediate backend/frontend team development and 100% aligned with Deliverables 01 & 02:

1. **Translated to English:** Translated all section headers, table columns, method notes, and consumption rules from Spanish to English.
2. **Added Explicit Parameter & Return Types:** Typed every method parameter and return value (`UUID`, `str`, `int`, `bool`, `Decimal`, `date`, `Sequence[T]`, `T`) matching `NUMERIC(14, 2)` and `UUID` primary/foreign keys.
3. **Avoided Python Keyword Shadowing:** Renamed filter parameters `type` → `category_type: CategoryType | None = None` (`repo.categories.list_by_user`) and `paymethod_type: PayMethodType | None = None` (`repo.paymethods.list_by_user`).
4. **Linked Repositories to Deliverable 01 Domain Classes:** Annotated each sub-repository (`repo.budgets`, `repo.category_budgets`, `repo.categories`, `repo.paymethods`, `repo.expenses`, `repo.incomes`) with the exact Deliverable 01 classes that consume it (`BudgetService`, `DefineBudget`, `RegisterExpense`, `BalanceManager`, etc.).
5. **Added Auxiliary Contract Types Section:** Explicitly defined `CategoryType`, `PayMethodType`, `ExpenseState`, `IncomeState`, `ExpenseFilters`, `IncomeFilters`, `CategoryTotal`, `RegistrationResult`, and `BudgetLimitStatus` so all team members share identical DTO/Enum definitions.
6. **Aligned Error & Soft-Delete Consumption Rules:** Mapped repository exceptions (`DuplicateError`, `ConstraintViolationError`, `ReferenceNotFoundError`, `StorageError`) directly to `RegistrationResult(status="Rejected" | "Failed", error="InvalidData" | "StorageError", alert=None)` and `BudgetService.define_monthly_budget` (`RuntimeError`), and documented `record_state = "Deleted"` vs `is_active = False`.
