# UN-Budget — Architecture, Design & Documentation Audit Report

**Date:** November 29, 2026  
**Scope:** Full audit of `docs/` (`01_Architectural_and_Detailed_Design.md`, `02_Interaction_and_Data_Design.md`, `db_diagram.md`, `docs/decisions/*`, `docs/requirements/*`, `docs/images/*`, and `docs/rfc_*`).  
**Reference Standards:** `docs/decisions/naming_convention.md`, `ADR-0001` through `ADR-0007`, `REQ-01`, and `REQ-02`.

---

## 1. Audit Scope & Reviewed Artifacts

Every document, decision record, requirement, and diagram in `docs/` was audited for cross-consistency, logic correctness, parameter/return-type alignment, and English standardization:

| Category | Audited Files |
| :--- | :--- |
| **Design Deliverables** | `docs/01_Architectural_and_Detailed_Design.md`, `docs/02_Interaction_and_Data_Design.md`, `docs/db_diagram.md` |
| **Architecture Decision Records** | `ADR-0001` through `ADR-0007`, `docs/decisions/naming_convention.md` |
| **Requirements** | `docs/requirements/REQ-01.md`, `docs/requirements/REQ-02.md` |
| **Diagrams (Images)** | `docs/images/Component_Diagram.jpg`, `docs/images/Architectural Hypothesis v0.1.png`, `docs/images/02_data_model.jpg`, `docs/images/sequence_diagram_expenses.png` |
| **RFCs** | `docs/rfc_proyect_proposal (WIP).md`, `docs/rfc_proyect_proposalAstro.md` |

---

## 2. Executive Summary of Findings

The audit uncovered **6 categories of defects** across the design documentation:

1. **Spanish-English Mixing:** Class diagrams, pseudocode, traceability tables, and ER references mixed Spanish identifiers (`Categoria`, `RegistrarGasto`, `gasto`, `Identificador_DB`, `modifica`, `RegistroGastos`, `Ingreso`) with English specifications.
2. **Method Signature, Parameter & Return-Type Mismatches:** Operations in Deliverable 1's class diagrams (`camelCase`, returning `Boolean` or inline tuples) did not match Deliverable 1's behavioral pseudocode (`RegistrarGasto: Boolean`), Deliverable 2's sequence diagrams (`snake_case` vs `camelCase`), or Deliverable 2's interface contract (`RegistrationResult`).
3. **Orphan / Non-Existent Class References:** Deliverable 1's `Budget Manager` diagram referenced classes that did not exist (`CategoryManager`, `ExpenseCategory`, `Categoria`) and had inverted dependency arrows.
4. **Behavioral & Business Rule Gaps in Sequence Diagrams:** The `Define Monthly Budget` sequence diagram omitted the mandatory check for an existing monthly budget (`REQ-01 AC-01.2`), omitted empty `allocations` validation (`BR-01`), and never invoked `Budget.add_or_update_category_limit`.
5. **Data Model & Type Inconsistencies:** Monetary amounts were typed as `Integer` in one diagram, `Double` in another, `Decimal` in the contract, and `numeric` in the ER diagram. `record_state` and `PAYMETHOD.type` enums differed between `db_diagram.md` and `02_Interaction_and_Data_Design.md`.
6. **Broken Image Links & Markdown Artifacts:** Both Deliverable 1 and Deliverable 2 had broken relative paths to `docs/images/`, and `db_diagram.md` contained stray placeholder characters (`dddd...`).

---

## 3. Detailed Findings & Resolutions

### 3.1 Language & Naming Convention Standardization

* **Standards Applied:** Per `docs/decisions/naming_convention.md`:
  * **Classes:** `PascalCase` (e.g., `RegisterExpense`, `BudgetService`, `Category`).
  * **Backend Methods, Attributes & Variables:** `snake_case` (e.g., `register_expense`, `amount_cop`, `user_id`).
  * **Language:** 100% English across all design deliverables, diagrams, and contracts.

| Location | Original Issue | Resolution Applied |
| :--- | :--- | :--- |
| `01_Architectural...` §3.2 (`Expense`, `Income`) | Used `Identificador_DB` and `modifica` | Replaced with `UUID` and `modifies`; converted attributes/methods to `snake_case`. |
| `01_Architectural...` §3.2 (`Budget Management`) | Referenced Spanish class `Categoria` (creating an orphan node in Mermaid) and non-existent `ExpenseCategory` / `CategoryManager` | Unified all references to `Category` and `BudgetRegister`. |
| `01_Architectural...` §3.3 | Class Responsibilities table listed `Categoria` | Updated to `Category` and aligned component names. |
| `01_Architectural...` §3.4 | Entire behavioral pseudocode used Spanish operation/variables (`RegistrarGasto(gasto:Gasto)`, `gasto.estado`, `gasto.monto`, `gasto.fechaCreacion`) | Translated 100% to English (`RegisterExpense.register_expense(expense: Expense)`, `expense.record_state`, `expense.amount_cop`, `expense.created_at`). |
| `01_Architectural...` §5 (Decision B) & §6 | Used Spanish class names (`RegistroGastos`, `ModificacionGastos`, `EliminarGastos`, `RegistrarIngreso`, `ProgramarIngreso`, `Gasto`, `Ingreso`, `GestionGastos`) | Replaced with canonical English class names (`RegisterExpense`, `ModifyExpense`, `RemoveExpense`, `RegisterIncome`, `ProgramIncome`, `Expense`, `Income`, `ExpenseManager`). |
| `02_Interaction...` §1.2, §2.4, §4 | Referenced Spanish names from Deliverable 1 (`RegistroGastos.RegistrarGasto`, `EliminarGastos`, `ProgramarIngreso`, `Categoría sin límite presupuestario`) | Updated all references to English canonical names (`RegisterExpense.register_expense`, `RemoveExpense`, `ProgramIncome`, `Category without budget limit`). |
| `db_diagram.md` | Contained stray text `ddddddddddddddddd` at top and bottom | Removed stray text and added proper document title. |

---

### 3.2 Method Signatures, Parameters & Return Types

#### A. Expense Registration (`REQ-02`)
* **Problem Found:**
  * Deliverable 1 §3.2 defined `RegisterExpense.registerExpense(expense: Expense)` returning an inline tuple `status:ENUM[...], error:String/None, alert:"Overrun"/None`.
  * Deliverable 1 §3.4 defined `RegistrarGasto(gasto: Gasto): Boolean` (returning a boolean, contradicting the `RegistrationResult` object).
  * Deliverable 2 §1.2 (`sequence_diagram_expenses.png`) used `recordExpense(expense)` and passed `expenseType` as an input parameter, whereas `Expense` in Deliverable 1 and `EXPENSE` in the ER model do **not** store `expense_type` (it is derived from `Category.type`).
  * Deliverable 2 §3 (Interface Contract) called `recordExpense(expense): RegistrationResult` and referenced diagram `1.1` instead of `1.2`.
* **Resolution Applied:**
  * Introduced `RegistrationResult` explicitly as a value object in Deliverable 1 §3.2 (`status: ENUM[Success, Rejected, Failed]`, `error: String | None`, `alert: String | None`).
  * Standardized the method signature across Deliverable 1 (§3.2, §3.4) and Deliverable 2 (§1.2, §3, §4) to:
    `RegisterExpense.register_expense(expense: Expense) -> RegistrationResult`
  * Added `user_id: UUID`, `category_id: UUID`, and `paymethod_id: UUID` to `Expense` in Deliverable 1 §3.2 so `BalanceManager.verify_category_limit(user_id, category_id, amount_cop)` has all required parameters.
  * Clarified in Deliverable 2 §3 that `expense_type` is resolved via `Category.type` (referenced by `category_id`), eliminating schema duplication.

#### B. Monthly Budget Definition (`REQ-01`)
* **Problem Found:**
  * Deliverable 1 §3.2 used `camelCase` (`defineMonthlyBudget`, `getBudget`, `addExpenseCategory`, `getCategories`), whereas Deliverable 2 §1.1 used `snake_case` (`define_monthly_budget`, `get_categories`, `define_budget`).
  * Deliverable 1 §3.2 had `CategoryBudget --> DefineBudget` (inverted dependency: an entity should not depend on an action/use-case class).
  * Deliverable 2 §1.1 called `B: create(...)` while its mapping table referenced `Budget.__init__`, skipped `get_budget(user_id, month, year)` (violating `REQ-01 AC-01.2`), and never passed `allocations` to `Budget.add_or_update_category_limit`.
* **Resolution Applied:**
  * Standardized all backend methods in Deliverable 1 §3.2 and Deliverable 2 §1.1 to `snake_case` (`define_monthly_budget`, `get_budget`, `get_categories`, `add_or_update_category_limit`, `define_budget`, `save`).
  * Corrected dependency arrows in Deliverable 1 §3.2 so `BudgetService` delegates to `DefineBudget` / `ModifyBudget` / `RemoveBudget` and `BudgetRegister` delegates to `AddCategory` / `ModifyCategory` / `RemoveCategory`.
  * Updated the Mermaid sequence diagram in Deliverable 2 §1.1 to:
    1. Call `get_budget(user_id, month, year)` first to prevent duplicate monthly budgets (`AC-01.2`).
    2. Validate `month` (1–12), non-empty `allocations` (`BR-01`), and non-negative amounts.
    3. Loop over `allocations` calling `add_or_update_category_limit(category, amount)` on `Budget`.

---

### 3.3 Data Model, Types & Enums Alignment

* **Problem Found:**
  * **Monetary types:** `01_Architectural...` used `Integer` (for `Expense`/`Income`) and `Double` (for `Budget`/`CategoryBudget`), `02_data_model.jpg` used `Double`, `02_Interaction...` §3 used `Decimal`, and `db_diagram.md` used `numeric`. Using floating-point `Double` for COP currency violates `ADR-0001` and `ADR-0002` (exact accounting precision).
  * **Timestamps:** `01_Architectural...` and `02_data_model.jpg` used `Date` for `created_at` and `updated_at`, while `db_diagram.md` used `timestamp`.
  * **Enums:** `db_diagram.md` had `EXPENSE.record_state` = `"Active, Cancelled"` and `INCOME.record_state` = `"Expected, Received, Cancelled"`, whereas `02_Interaction...` §2.2 & §2.4 specified `"Active, Deleted"` and `"Scheduled, Received, Deleted"`. Also `02_Interaction...` §2.2 omitted `"Digital Wallet"` from `PAYMETHOD.type` and omitted `is_custom` from `CATEGORY`.
* **Resolution Applied:**
  * Standardized monetary types to `Decimal` (domain/code) and `numeric` (PostgreSQL ER model).
  * Standardized audit timestamps to `DateTime` (domain/code) and `timestamp` (PostgreSQL ER model).
  * Synchronized `db_diagram.md` and `02_Interaction_and_Data_Design.md` enums to:
    * `CATEGORY.type`: `Need | Want | Saving/Debt`
    * `PAYMETHOD.type`: `Bank | Cash | Digital Wallet`
    * `EXPENSE.record_state`: `Active | Deleted`
    * `INCOME.record_state`: `Scheduled | Received | Deleted`
  * Added `CATEGORY.is_custom` and `UNIQUE (user_id, month, year)` on `BUDGET` to `02_Interaction_and_Data_Design.md` §2.2.

---

### 3.4 Component Naming & Traceability

* **Problem Found:**
  * Component names varied across documents: `Balance Manager` vs `Balance & Metrics Calculator`; `Transaction Management` vs `Transaction & Movement Manager`; `Budget Management` vs `Budget Manager`; `Finance Repository` vs `Financial Repository` vs `FinancialRegistryRepository`; `Dashboard UI` vs `Metrics & Dashboard Viewer`.
  * `01_Architectural...` §6 Traceability table had an empty `Class(es)` cell for `REQ-01`.
* **Resolution Applied:**
  * Standardized primary component names to match `docs/images/Component_Diagram.jpg` (`Web App`, `Dashboard UI`, `Balance Manager`, `User Management`, `Budget Management`, `Account & Payment Method Manager`, `Transaction Management`, `Finance Repository`, `User Repository`), while preserving cross-reference notes where `ADR-0006` or repository class names appear.
  * Completed the `REQ-01` row in `01_Architectural...` §6 Traceability with all `Budget Management` classes.

---

### 3.5 Broken Asset Paths & Typos

| File | Original | Fixed |
| :--- | :--- | :--- |
| `01_Architectural_and_Detailed_Design.md` (line 57) | `![Component Diagram](./Component_Diagram.jpg)` | `![Component Diagram](./images/Component_Diagram.jpg)` |
| `01_Architectural_and_Detailed_Design.md` (line 62) | `REQ, 04 REQ-06` | `REQ-04, REQ-06` |
| `02_Interaction_and_Data_Design.md` (line 26-27) | `25/10/2026 October 10th, 2026` and `docs/design/01_...` | `October 25th, 2026` and `docs/01_Architectural_and_Detailed_Design.md` |
| `02_Interaction_and_Data_Design.md` (line 102) | `1.2 Expenses Regiter` | `1.2 Expenses Register` |
| `02_Interaction_and_Data_Design.md` (line 139) | `![Entity-Relationship Data Model](./02_data_model.jpg)` | `![Entity-Relationship Data Model](./images/02_data_model.jpg)` |
| `02_Interaction_and_Data_Design.md` (line 187) | `(from diagram 1.1, message recordExpense(expense))` | `(from diagram 1.2, mapped from recordExpense(expense) to RegisterExpense.register_expense(expense))` |
| `02_Interaction_and_Data_Design.md` (lines 227-228) | `greather than zero`, `were delete` | `greater than zero`, `were deleted` |

---

## 4. Canonical Reference Summary (Source of Truth)

Future backend/frontend implementation must adhere to these canonical definitions:

* **Expense Registration:** `RegisterExpense.register_expense(expense: Expense) -> RegistrationResult`
  * `Expense`: `id: UUID`, `user_id: UUID`, `category_id: UUID`, `paymethod_id: UUID`, `amount_cop: Decimal`, `date: Date`, `record_state: ExpenseState`, `created_at: DateTime`, `updated_at: DateTime`
  * `RegistrationResult`: `status: Success | Rejected | Failed`, `error: String | None`, `alert: "Overrun" | None`
* **Monthly Budget:** `BudgetService.define_monthly_budget(user_id: UUID, month: int, year: int, allocations: dict[UUID, Decimal]) -> Budget`
  * Checks `BudgetService.get_budget(user_id, month, year)` first (`UNIQUE (user_id, month, year)`).
  * Validates categories via `BudgetRegister.get_categories(user_id)`.
* **Budget Overrun Check:** `BalanceManager.verify_category_limit(user_id: UUID, category_id: UUID, amount_cop: Decimal) -> BudgetLimitStatus`

---

## 5. Notes on Binary Images & Historical Artifacts

1. **Binary Diagrams (`docs/images/`):**
   * `sequence_diagram_expenses.png` is a static PNG image that still displays `recordExpense(expense)`, `Transaction & Movement Manager`, `Financial Repository`, and minor label typos (`regisrationResult`, `non-positive mount`, `IPersistence Fairule`). A clarifying note was added in `02_Interaction_and_Data_Design.md` §1.2; if you re-export this diagram from draw.io/PlantUML, update those labels to `register_expense(expense)`, `Transaction Management`, and `Finance Repository`.
   * `02_data_model.jpg` is a static JPG that uses `Double` instead of `numeric`, `Date` instead of `timestamp`, and omits `CATEGORY.is_custom`. `docs/db_diagram.md` (Mermaid) serves as the up-to-date editable ER source of truth.
   * `Architectural Hypothesis v0.1.png` is the early Class 11 Spanish draft, superseded by `Component_Diagram.jpg` (English).
2. **Historical ADRs, RFCs & Requirements:**
   * `ADR-0001` through `ADR-0005`, `ADR-0007`, `naming_convention.md`, `REQ-01.md`, `REQ-02.md`, and the RFCs were written in Spanish during earlier course milestones. Per ADR immutability guidelines, their historical content was preserved untouched. (Note: `ADR-0004` lists date `2025-09-14` instead of `2026-09-14`, and `REQ-01.md` / `REQ-02.md` contain a duplicate `## 6. Validation — Quality Gate` heading).

---
**Yes, I found specific mistakes, typos, and inconsistencies across the 4 image files in `docs/images/`. Here is the breakdown for each image:** 

---

### 1. [sequence_diagram_expenses.png](file:///c:/Users/Joger%20Munoz/Desktop/UN%20XIII/IngeSoft1/UN-budget/docs/images/sequence_diagram_expenses.png)
* **Method & Component Naming Mismatches:**
  * Uses `recordExpense(expense)` instead of the standardized `register_expense(expense)` (from `RegisterExpense`).
  * Uses `Transaction & Movement Manager` and `Financial Repository` instead of `Transaction Management` and `Finance Repository` (as defined in `Component_Diagram.jpg`).
  * Uses `camelCase` (`submitExpense`, `recordExpense`, `verifyCategoryLimit`) instead of `snake_case` per `naming_convention.md`.
* **Parameter Mismatch:**
  * `submitExpense` passes `expenseType` as a separate parameter, even though `EXPENSE` in the data model does not have an `expense_type` column (it is derived from `Category.type`).
* **Typos & Grammar Errors in Labels:**
  * `regisrationResult` (missing `t` in `registrationResult`) on the first return arrow.
  * `non-positive mount` (instead of `non-positive amount`).
  * `IPersistence Fairule` (instead of `Persistence Failure`).
  * `display expense registered successful` (instead of `successfully`).

---

### 2. [02_data_model.jpg](file:///c:/Users/Joger%20Munoz/Desktop/UN%20XIII/IngeSoft1/UN-budget/docs/images/02_data_model.jpg)
* **Monetary Data Type (`Double` vs `numeric`/`Decimal`):**
  * `CATEGORY_BUDGET.allocated_amount`, `EXPENSE.amount_cop`, and `INCOME.amount_cop` are typed as `Double`. Using floating-point `Double` for COP currency violates `ADR-0001` and `ADR-0002`, which require exact `numeric`/`Decimal` precision.
* **Timestamp Data Type (`Date` vs `timestamp`):**
  * `USER.registration_date`, `BUDGET.created_at`, `EXPENSE.created_at`/`updated_at`, and `INCOME.created_at`/`updated_at` are typed as `Date` instead of `timestamp` (as in `db_diagram.md`).
* **Missing Attribute & Constraints:**
  * `CATEGORY` is missing the `is_custom` (`Boolean`) attribute that exists in `db_diagram.md` and `01_Architectural_and_Detailed_Design.md`.
  * Missing `UNIQUE (user_id, month, year)` on `BUDGET` (required by `REQ-01 AC-01.2`) and `UNIQUE (user_id, name)` on `CATEGORY` (required by `BR-04`).
* **Visual Overlap:**
  * At the bottom, the relationship labels `allocated` and `classifies` overlap each other between `CATEGORY`, `CATEGORY_BUDGET`, and `EXPENSE`.

---

### 3. [Component_Diagram.jpg](file:///c:/Users/Joger%20Munoz/Desktop/UN%20XIII/IngeSoft1/UN-budget/docs/images/Component_Diagram.jpg)
* **Overall:** This is the cleanest diagram and is already in English.
* **Minor Component Naming Drift:**
  * It names the components `Balance Manager`, `Dashboard UI`, `Finance Repository`, `Budget Management`, and `Transaction Management`.
  * Later documents (`01_Architectural_and_Detailed_Design.md` and `ADR-0006`) drifted to `Balance & Metrics Calculator`, `Metrics & Dashboard Viewer`, `Financial & Transactional Registry`, `Budget Manager`, and `Transaction & Movement Manager`.

---

### 4. [Architectural Hypothesis v0.1.png](file:///c:/Users/Joger%20Munoz/Desktop/UN%20XIII/IngeSoft1/UN-budget/docs/images/Architectural%20Hypothesis%20v0.1.png)
* **Language:** Entirely in Spanish (*Presentación*, *Lógica*, *Datos*, *Usuario Final*, *Gestor de balances*, *Repositorio de finanzas*, etc.).
* **Status:** It is the early Class 11 draft, already superseded by `Component_Diagram.jpg`.