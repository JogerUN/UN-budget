# UN-Budget — Step-by-Step Architecture & Design Consistency Verification Roadmap

**Purpose:** A repeatable, step-by-step verification checklist to validate that every requirement, component, class, method signature, sequence flow, and database table in `UN-Budget` is logically sound, complete, and 100% consistent across all documentation and code.

---

## Step 1: Verify Naming Conventions & Language (`naming_convention.md`)

1. **Language Check:** Confirm all design deliverables (`01_Architectural_and_Detailed_Design.md`, `02_Interaction_and_Data_Design.md`, `db_diagram.md`) use **English** for all component names, classes, methods, attributes, enums, and diagram labels.
2. **Backend Naming Rules:**
   - Classes: `PascalCase` (e.g., `RegisterExpense`, `BudgetService`, `CategoryBudget`).
   - Methods, functions, attributes, and variables: `snake_case` (e.g., `register_expense`, `define_monthly_budget`, `amount_cop`, `user_id`).
   - Constants & Enums: `SCREAMING_SNAKE_CASE` for constants; `PascalCase` for enum names (`ExpenseState`, `CategoryType`).
3. **Frontend Naming Rules:**
   - Components & Layouts: `PascalCase` (`MessageCard.astro`, `BaseLayout.astro`).
   - Routes & Scripts: `kebab-case` (`api-client.js`).

---

## Step 2: Verify Component Boundaries & ADRs (`01_Architectural_and_Detailed_Design.md` §2.2 & `Component_Diagram.jpg`)

Check that every component in the Component Diagram matches the Responsibilities Table and obeys the Architecture Decision Records:

1. **Presentation Layer Isolation (`ADR-0004`, `ADR-0006`):**
   - `Web App` only calls Logic Layer components (`User Management`, `Budget Management`, `Account & Payment Method Manager`, `Transaction Management`).
   - `Dashboard UI` only requests pre-computed summaries from `Balance Manager` (never queries `Finance Repository` directly or computes balance math in the browser).
2. **Logic Layer Responsibilities:**
   - `Transaction Management` owns `EXPENSE` and `INCOME` lifecycles.
   - `Budget Management` owns `BUDGET`, `CATEGORY_BUDGET`, and `CATEGORY`.
   - `Account & Payment Method Manager` owns `PAYMETHOD`.
   - `User Management` owns `USER` and authentication.
   - `Balance Manager` computes metrics and budget overruns on demand without storing balances.
3. **Data Layer Isolation (`ADR-0001`, `ADR-0007`):**
   - Only Logic Layer components communicate with `Finance Repository` and `User Repository`.
   - Every table/entity has **exactly one** authoritative owner (`02_Interaction_and_Data_Design.md` §2.3).

---

## Step 3: Verify Class Diagrams Against Component Responsibilities (`01_Architectural_and_Detailed_Design.md` §3.2)

For each component in §3.2, verify:

1. **No Orphan or Ghost Classes:** Every class referenced in a parameter, return type, or arrow (e.g., `Category`, `BudgetRegister`, `RegistrationResult`) must actually exist in the diagram.
2. **Correct Dependency Direction:**
   - Service/orchestrator classes (`BudgetService`, `BudgetRegister`) delegate to action/use-case classes (`DefineBudget`, `AddCategory`) — never the reverse.
   - Domain entities (`Budget`, `Expense`, `Category`) do **not** depend on action/service classes.
3. **Type Alignment with PostgreSQL:**
   - All primary and foreign keys use `UUID`.
   - All monetary values (`amount_cop`, `allocated_amount`) use `Decimal` (Python) / `numeric` (PostgreSQL) — **never** `Integer` or `Double`/`Float` (`ADR-0001`, `ADR-0002`).
   - All audit timestamps (`created_at`, `updated_at`, `registration_date`) use `DateTime` / `timestamp`.

---

## Step 4: Trace End-to-End Behavioral Flows (`02_Interaction_and_Data_Design.md` §1 & §3)

Walk through each sequence diagram message-by-message and verify **Caller → Method → Parameters → Return Type → Postcondition**:

### Flow A: Define Monthly Budget (`REQ-01`)
1. `Web App` → `BudgetService.define_monthly_budget(user_id, month, year, allocations)`
2. **Duplicate Check (`AC-01.2`):** `BudgetService` calls `get_budget(user_id, month, year)`. If a budget exists, return it for editing instead of creating a duplicate.
3. **Category Validation:** `BudgetService` calls `BudgetRegister.get_categories(user_id)` to ensure all `category_id` keys in `allocations` belong to the user or are system defaults.
4. **Input Validation (`BR-01`, `BR-06`):** Reject if `month` is not in `1..12`, `allocations` is empty, or any `amount < 0` → raise `ValueError`.
5. **Entity Construction:** Instantiate `Budget(user_id, month, year, currency="COP")` and call `add_or_update_category_limit(category, amount)` for each allocation.
6. **Execution & Persistence:** Call `DefineBudget.define_budget(budget_instance)` and persist via `FinancialRegistryRepository.save(budget_instance)`.

### Flow B: Register Expense (`REQ-02`)
1. `Web App` → `RegisterExpense.register_expense(expense: Expense)`
2. **Input & Ownership Validation (`Need-01`, `REQ-02`):** Verify `amount_cop > 0`, `date` is valid, and `category_id` / `paymethod_id` exist and belong to `user_id`.
   - *Failure path:* Return `RegistrationResult(status="Rejected", error="InvalidData", alert=None)` without persisting.
3. **State & Audit Setup:** Set `record_state = "Active"`, `created_at`, `updated_at`.
4. **Persistence:** Call `Finance Repository.save(expense)`.
   - *Failure path:* Return `RegistrationResult(status="Failed", error="StorageError", alert=None)` with no partial writes.
5. **Non-Blocking Overrun Check (`BR-02`):** **After** `save` succeeds, call `BalanceManager.verify_category_limit(user_id, category_id, amount_cop)`.
   - If exceeded: return `RegistrationResult(status="Success", error=None, alert="Overrun")`.
   - If within limit or category has no budget limit: return `RegistrationResult(status="Success", error=None, alert=None)`.

---

## Step 5: Verify Data Model & Database Constraints (`db_diagram.md` & `02_Interaction_and_Data_Design.md` §2)

Check that every business rule that can be enforced at the database level has a matching constraint:

| Rule | Expected Database Constraint | Target Table |
| :--- | :--- | :--- |
| **BR-06** (COP only) | `currency VARCHAR NOT NULL CHECK (currency = 'COP')` | `BUDGET` |
| **REQ-01 AC-01.2** (1 budget/month) | `UNIQUE (user_id, month, year)` | `BUDGET` |
| **BR-04** (Unique category names/user) | `UNIQUE (user_id, name)` | `CATEGORY` |
| **BR-05** (3 expense types) | `type ENUM('Need', 'Want', 'Saving/Debt') NOT NULL` | `CATEGORY` |
| **REQ-02** (Positive expense) | `amount_cop NUMERIC NOT NULL CHECK (amount_cop > 0)` | `EXPENSE` |
| **REQ-11** (Soft delete only) | `record_state ENUM('Active', 'Deleted') NOT NULL` / `('Scheduled', 'Received', 'Deleted')` | `EXPENSE` / `INCOME` |
| **BR-03** (Scheduled vs received income) | `expected_date DATE NOT NULL`, `CHECK (record_state <> 'Received' OR actual_date IS NOT NULL)` | `INCOME` |
| **Need-01** (Data isolation) | `user_id UUID NOT NULL REFERENCES USER(id)` on all user-owned tables | All tables |

---

## Step 6: Cross-Check Against FastAPI & Astro Implementation

Before merging any feature PR into `main`, verify:
1. **Pydantic Schemas (`src/backend/app/schemas/`):** Field names and types match the Interface Contracts (`UUID`, `Decimal`, `date`, `datetime`, `RegistrationResult`).
2. **SQLAlchemy Models (`src/backend/app/models/`):** Column names, `Numeric` precision, `Enum` values, and `UNIQUE`/`CHECK` constraints match `db_diagram.md`.
3. **Repositories & Services (`src/backend/app/repositories/`, `services/`):** Method names match the Class & Sequence Diagrams (`register_expense`, `define_monthly_budget`, `get_budget`, `verify_category_limit`).
4. **API Endpoints (`src/backend/app/api/v1/endpoints/`):** Return HTTP status codes and JSON payloads that match the `RegistrationResult` contract expected by `src/frontend/src/scripts/api-client.js`.
