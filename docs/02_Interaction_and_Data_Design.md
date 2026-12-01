<!--
HOW TO USE THIS TEMPLATE
------------------------
1. Copy this file to docs/design/02_Interaction_and_Data_Design.md in your team repository.
2. This is v1.0 of work you started in Class 13 ("Interaction & Contracts Design v0.1").
   It builds on Deliverable 1 and must stay consistent with it. If making behavior and data
   concrete reveals a problem in Deliverable 1, update Deliverable 1 and say so in Section 4.
3. Use YOUR project. Generic examples are reference material only.
4. Sequence diagrams are derived from the Use Cases in your requirements. Do not invent
   business behavior. If something is not specified, mark it as an assumption or an Open Question.
5. If nothing in your system needs to persist, say so in Section 2.1 with your reasons. Do not
   invent a database.
6. Diagrams: Mermaid is preferred (renders on GitHub). PlantUML or another tool is accepted if
   the exported image is committed and embedded in this file.
   Optionally, also add a JPG of each diagram in docs/design/diagrams/ (the Markdown prevails if they differ).
7. Read Design_Deliverable_2_Example.md for the expected level of detail. Do not copy it.
-->

# UN-Budget — Interaction & Data Design v1.0

| | |
| --- | --- |
| **Team** | UN-budget | Grupo 5 - Ingesoft I |
| **Members** | David Esteban Sainea Rubio, Samuel Benitez, Kevin Florez, Miguel Angel Guativa Archila, Joger Ivan Munoz Duenas |
| **Status** | Approved |
| **Date** | October 25th, 2026 |
| **Inputs** | `docs/01_Architectural_and_Detailed_Design.md`, Use Cases in `docs/requirements/`, Interaction & Contracts Design v0.1 (Class 13) |

---

## 1. Behavior — Selected Use Cases

<!-- Select **two** important use cases from your own project that involve meaningful interaction between components. One of them should be the use case of your capstone requirement.-->

### 1.1 Define Monthly Budget — from requirement [REQ-01]

---

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Web App
    participant BS as BudgetService
    participant BR as BudgetRegister
    participant B as Budget
    participant DB as DefineBudget
    participant Repo as FinancialRegistryRepository

    User->>UI: Submit monthly budget allocations (COP)
    activate UI
    UI->>BS: define_monthly_budget(user_id, month, year, allocations)
    activate BS

    BS->>BS: get_budget(user_id, month, year)
    alt Budget already exists for month/year
        BS-->>UI: Return existing Budget (prompt edit instead of duplicate)
        UI-->>User: Display existing budget for editing
    else No budget exists yet
        BS->>BR: get_categories(user_id)
        activate BR
        BR-->>BS: categories_list
        deactivate BR

        alt Invalid month (<1 or >12), empty allocations, or negative amount
            BS-->>UI: ValueError: Invalid budget parameters
            UI-->>User: Display validation error message
        else Valid parameters
            BS->>B: Budget(user_id, month, year, currency="COP")
            activate B
            B-->>BS: budget_instance
            deactivate B

            loop For each (category, amount) in allocations
                BS->>B: add_or_update_category_limit(category, amount)
                activate B
                B-->>BS: updated
                deactivate B
            end

            BS->>DB: define_budget(budget_instance, allocations)
            activate DB
            DB-->>BS: category_budgets
            deactivate DB

            alt Action execution or storage failed
                BS-->>UI: RuntimeError: Action or storage execution failed
                UI-->>User: Display execution error
            else Action executed successfully
                BS->>Repo: save_all([budget_instance, *category_budgets])
                activate Repo
                Repo-->>BS: saved_entities
                deactivate Repo

                BS-->>UI: Budget created successfully
                UI-->>User: Display monthly budget overview in COP
            end
        end
    end

    deactivate BS
    deactivate UI
```

| Use Case Step / Flow | Message(s) in the Diagram | Information Exchanged | Operation defined in (Deliverable 1) |
| --- | --- | --- | --- |
| **Main Flow - Step 1** | `define_monthly_budget(user_id, month, year, allocations)` | `user_id: UUID`, `month: Int`, `year: Int`, `allocations: Map<UUID, Decimal>` in COP | `BudgetService.define_monthly_budget` |
| **Main Flow - Step 2** | `get_budget(user_id, month, year)` | Existing monthly budget check (enforces 1 budget/month per REQ-01 AC-01.2) | `BudgetService.get_budget` |
| **Main Flow - Step 3** | `get_categories(user_id)` | Category validation request | `BudgetRegister.get_categories` |
| **Main Flow - Step 4** | `Budget(user_id, month, year, currency="COP")` & `add_or_update_category_limit(category, amount)` | Budget entity initialization & `CategoryBudget` limit entries | `Budget.__init__`, `Budget.add_or_update_category_limit` |
| **Main Flow - Step 5** | `define_budget(budget_instance, allocations)` | Configured `Budget` domain object and category allocation map; returns `category_budgets` | `DefineBudget.define_budget` |
| **Main Flow - Step 6** | `save_all([budget_instance, *category_budgets])` | Validated `Budget` and its `CategoryBudget` rows persisted in one flush (`BR-01`) | `FinancialRegistryRepository.save_all` |
| **Alternative Flow (Input Validation Error)** | `ValueError: Invalid budget parameters` | Exception raised when `allocations` is empty, `month` not in 1–12, or `amount < 0` | Input validation checks in `BudgetService.define_monthly_budget` |
| **Exception Path (Execution / Storage Error)** | `RuntimeError: Action or storage execution failed` | Exception raised when `DefineBudget.define_budget` or repository `save_all` fails | Execution and persistence check block in `BudgetService.define_monthly_budget` |

### 1.2 Expenses Register — from requirement [REQ-02]

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Web App
    participant RE as RegisterExpense
    participant Repo as Finance Repository
    participant BM as Balance Manager

    User->>UI: submit_expense(amount_cop, date, paymethod_id, category_id)
    activate UI
    UI->>RE: register_expense(expense)
    activate RE

    RE->>RE: validate_fields_and_ownership(expense)
    alt Invalid expense data (amount_cop <= 0, missing fields, or invalid category/paymethod)
        RE-->>UI: RegistrationResult(status="Rejected", error="InvalidData", alert=None)
        UI-->>User: Display validation error message
    else Valid expense data
        RE->>RE: set record_state="Active"
        RE->>Repo: save(expense)
        Note right of Repo: created_at and updated_at are assigned by the database

        alt Persistence failure (StorageError)
            activate Repo
            Repo-->>RE: raises StorageError
            deactivate Repo
            RE-->>UI: RegistrationResult(status="Failed", error="StorageError", alert=None)
            UI-->>User: Display registration failure message
        else Persistence successful
            activate Repo
            Repo-->>RE: saved_expense
            deactivate Repo
            RE->>BM: verify_category_limit(user_id, category_id, amount_cop, date)
            activate BM

            alt Expense exceeds category budget limit
                BM-->>RE: BudgetLimitStatus(is_overrun=True, alert="Overrun")
                RE-->>UI: RegistrationResult(status="Success", error=None, alert="Overrun")
                UI-->>User: Display expense registered successfully with overrun alert
            else Expense within limit or category has no budget limit
                BM-->>RE: BudgetLimitStatus(is_overrun=False, alert=None)
                RE-->>UI: RegistrationResult(status="Success", error=None, alert=None)
                UI-->>User: Display expense registered successfully
            end
            deactivate BM
        end
    end

    deactivate RE
    deactivate UI
```

---

| Use Case Step / Flow | Message(s) in the Diagram | Information Exchanged | Operation defined in (Deliverable 1) |
| --- | --- | --- | --- |
| **Main flow, steps 1–4:** User completes and submits expense form | `submit_expense` | `amount_cop`, `date`, `paymethod_id`, `category_id` (`expense_type` derived via `Category.type`) | Handled by `Web App` (transaction registration capability, **Section 2.2**) |
| **Main flow, step 5:** Coordinate input validation | `register_expense(expense)` | `expense: Expense` domain entity | `RegisterExpense.register_expense(expense)` (**Section 3.2** and **3.4**) |
| **Main flow, step 6:** Persist valid expense in storage | `save(expense)` | `expense: Expense` domain entity | `Finance Repository` storage capability (**Section 2.2**) |
| **Main flow, steps 7–9:** Verify category budget limit and detect overrun | `verify_category_limit(user_id, category_id, amount_cop, date)`, `BudgetLimitStatus(is_overrun=True, alert="Overrun")` | `user_id`, `category_id`, `amount_cop`, `date`. The expense `date` selects the budget month and the period summed with `sum_for_category`. Because `save` already flushed the expense, that sum already includes it, so `amount_cop` is not added again. Returns the overrun flag and alert | `Balance Manager` alert on overruns capability (**Section 2.2** and **Section 5 Decision A**) |
| **Main flow, step 10:** Confirm registered expense with visual overrun alert | Nested `alt` branch, `RegistrationResult(status="Success", error=None, alert="Overrun")` | `RegistrationResult` containing `status="Success"` and `alert="Overrun"` | Implements Business Rule BR-02 (non-blocking registration with alert, **Section 3.4**) |
| **Alternative flow:** Expense remains within budget limit (no overrun) | `BudgetLimitStatus(is_overrun=False, alert=None)`, `RegistrationResult(status="Success", error=None, alert=None)` | Success confirmation payload with empty alert | **Alternative flow** in **REQ-02** (§4.3) and **Acceptance Criteria** (§4.2 Scenario 1) |
| **Alternative flow / Edge case:** Category has no budget limit defined | `BudgetLimitStatus(is_overrun=False, alert=None)`, `RegistrationResult(status="Success", error=None, alert=None)` | Success confirmation payload without budget comparison | **Exception flow** in **REQ-02** (*Category without budget limit*) |
| **Exception flow 1:** Invalid expense data or missing mandatory fields | First `alt` branch (`RegistrationResult(status="Rejected", error="InvalidData", alert=None)`) | Validation rejection status and error code | `RegisterExpense` validation check (**Section 3.4**) |
| **Exception flow 2:** Storage / database persistence failure | Second `alt` branch (`RegistrationResult(status="Failed", error="StorageError", alert=None)`) | Storage failure status and persistence error code | Non-happy path in **Section 3.4** |

*Check each message: does it have a purpose? Is the order correct? Is every important response shown? Are the relevant failure paths covered? Does the interaction satisfy the use case?*

## 2. Data Design

### 2.1 Principal information the system needs

| Information | Needed by (use cases) | Persisted? | Why (or why not) |
| --- | --- | --- | --- |
| **User Profile & Credentials** (`USER`) | Need-01, REQ-01 | Yes | To authenticate users and guarantee that each person only accesses their own financial data. |
| **Budgets & Limits** (`BUDGET`, `CATEGORY_BUDGET`) | REQ-01, REQ-06 | Yes | Required to maintain the monthly planning and compare limits against actual spending over time. |
| **Categories** (`CATEGORY`) | REQ-01, REQ-02, REQ-07 | Yes | Needed to classify transactions (BR-05) and persist custom categories created by the user (BR-04). |
| **Payment Methods** (`PAYMETHOD`) | REQ-02, REQ-05 | Yes | Essential to track the source of funds (e.g., Cash, Bank Accounts) when recording a transaction. |
| **Financial Transactions** (`EXPENSE`, `INCOME`) | REQ-02, REQ-03, REQ-04, REQ-06 | Yes | Core accounting data (REQ-11). They use soft deletion (`record_state`) instead of hard deletion to preserve historical data for the Balance Manager. |

### 2.2 Data model

Choose the representation that fits your persistence approach and **justify it in one or two sentences**:
> **Option A — Relational:** We chose a Relational representation (Entity-Relationship) to strictly enforce data integrity (REQ-11). By linking expenses, incomes, and budgets directly to a `USER`, `CATEGORY`, and `PAYMETHOD` through Foreign Keys (FK), we prevent orphaned financial records and ensure consistent metric calculations. Furthermore, a many-to-many intermediate table (`CATEGORY_BUDGET`) allows a single budget to hold multiple limits and categories to evolve independently across months.

```mermaid
erDiagram
    USER ||--o{ BUDGET : defines
    USER ||--o{ CATEGORY : creates
    USER ||--o{ PAYMETHOD : manages
    USER ||--o{ INCOME : logs
    USER ||--o{ EXPENSE : logs

    BUDGET ||--|{ CATEGORY_BUDGET : contains
    CATEGORY ||--o{ CATEGORY_BUDGET : allocated_in
    CATEGORY ||--o{ EXPENSE : classifies
    PAYMETHOD ||--o{ EXPENSE : funds

    USER {
        uuid id PK
        string first_name
        string last_name
        string email UK
        string password_hash
        timestamp registration_date
    }

    BUDGET {
        uuid id PK
        uuid user_id FK "UK (user_id, month, year)"
        int month
        int year
        string currency "CHECK (currency = 'COP')"
        timestamp created_at
    }

    CATEGORY {
        uuid id PK
        uuid user_id FK "NOT NULL; partial UK (user_id, name) WHERE is_active"
        string name
        enum type "Need, Want, Saving/Debt"
        boolean is_custom
        boolean is_active
    }

    PAYMETHOD {
        uuid id PK
        uuid user_id FK "UK (user_id, name)"
        string name
        enum type "Bank, Cash, Digital Wallet"
        boolean is_active
    }

    CATEGORY_BUDGET {
        uuid id PK
        uuid budget_id FK "UK (budget_id, category_id)"
        uuid category_id FK
        numeric allocated_amount "NUMERIC(14, 2) CHECK (>= 0)"
    }

    EXPENSE {
        uuid id PK
        uuid user_id FK
        uuid category_id FK
        uuid paymethod_id FK
        numeric amount_cop "NUMERIC(14, 2) CHECK (> 0)"
        date date
        enum record_state "Active, Deleted"
        timestamp created_at
        timestamp updated_at
    }

    INCOME {
        uuid id PK
        uuid user_id FK
        string source
        numeric amount_cop "NUMERIC(14, 2) CHECK (> 0)"
        date expected_date
        date actual_date "nullable"
        enum record_state "Scheduled, Received, Deleted"
        timestamp created_at
        timestamp updated_at
    }
```

> **Precision Note:** All monetary columns (`allocated_amount`, `amount_cop`) are stored as `NUMERIC(14, 2)` in PostgreSQL and mapped to `Decimal` in Python. The legacy `docs/images/02_data_model.jpg` is superseded by the Mermaid ER model and table below.

| Entity / document type | Meaning in the system | Identifier | Constraints (required, unique, allowed values) |
| --- | --- | --- | --- |
| **USER** | End user profile and authentication data. | `id` (UUID) | `email` (Required, Unique), `password_hash` (Required), `first_name` (Required), `last_name` (Required). |
| **BUDGET** | A user's financial plan for a specific month and year. | `id` (UUID) | `user_id` (FK, Required), `currency` (Required, `CHECK (currency = 'COP')`), `UNIQUE (user_id, month, year)`. |
| **CATEGORY** | Classification for expenses (default copied per user or custom). | `id` (UUID) | `user_id` (FK, Required), `name` (Partial Unique Index `UNIQUE (user_id, name) WHERE is_active`), `type` (Enum: `Need`, `Want`, `Saving/Debt`), `is_custom` (Boolean), `is_active` (Boolean, soft-deactivated, never hard-deleted). |
| **CATEGORY_BUDGET** | The specific monetary limit assigned to a category in a budget. | `id` (UUID) | `budget_id` (FK), `category_id` (FK), `UNIQUE (budget_id, category_id)`, `allocated_amount` (`NUMERIC(14, 2)`, Required, `>= 0`). |
| **PAYMETHOD** | Source of money (Bank account, Cash, Digital Wallet). | `id` (UUID) | `user_id` (FK, Required), `name` (`UNIQUE (user_id, name)`), `type` (Enum: `Bank`, `Cash`, `Digital Wallet`), `is_active` (Boolean, deactivated with `is_active = false`, never hard-deleted). |
| **EXPENSE** | A record of money spent by the user (type derived from `CATEGORY.type`). | `id` (UUID) | `amount_cop` (`NUMERIC(14, 2)`, Required, `CHECK (> 0)`), `record_state` (Enum: `Active`, `Deleted`), no separate `expense_type` column. |
| **INCOME** | A record of money received or expected to be received. | `id` (UUID) | `amount_cop` (`NUMERIC(14, 2)`, Required, `CHECK (> 0)`), `record_state` (Enum: `Scheduled`, `Received`, `Deleted`), `CHECK (record_state <> 'Received' OR actual_date IS NOT NULL)`. |

### 2.3 Data Ownership

| Information | Authoritative owner (component responsible for maintaining it) | Consumed by (uses it without owning it) | Access through |
| --- | --- | --- | --- |
| User account (credentials, profile, session) | User Management (persisted in User Repository) | Budget Management, Account & Payment Method Manager, Transaction Management, Balance Manager | User Management's authentication and profile capability |
| Monthly budget and category limits | Budget Management (persisted in Finance Repository) | Balance Manager, Transaction Management | `get_budget(user_id, month, year)` |
| Expense categories and their type | Budget Management (persisted in Finance Repository) | Transaction Management | `get_categories(user_id)`. Transactions only reference `category_id` |
| Payment methods and bank accounts | Account & Payment Method Manager (persisted in Finance Repository) | Transaction Management | Account & Payment Method Manager's payment method validation capability |
| Expenses and incomes | Transaction Management (persisted in Finance Repository) | Balance Manager | Transaction Management's transaction query capability |
| Balances | Balance Manager (not persisted, recomputed on demand per ADR-0006) | Dashboard UI | Balance Manager's metrics capability |

### 2.4 Business rules and invariants enforced in data

Each rule is enforced in the component that owns the data (Section 2.3). When the rule can be written as a database constraint, the Finance or User Repository (PostgreSQL, ADR-0001) enforces it as well, as a second line of defense. Rules that depend on calculations or on how the system should behave stay in component logic only, on purpose.

| Business rule or invariant | Where it is enforced (component logic / data constraint / both) | How |
| --- | --- | --- |
| **BR-06** — All monetary amounts are in Colombian Pesos (COP). | Both | `BudgetService` always creates a `Budget` with `currency="COP"` (diagram 1.1, step 4). `BUDGET.currency` is `NOT NULL` with `CHECK (currency = 'COP')`. `EXPENSE` and `INCOME` have no currency column: the amount is stored only as `amount_cop`, so a transaction cannot be stored in another currency. |
| **BR-05** — Every category, and therefore every expense, belongs to exactly one of three types: Need, Want, Saving/Investment/Debt. | Both | `AddCategory` and `ModifyCategory` (Budget Management) reject any other type. `CATEGORY.type` is a `NOT NULL` enum (`Need`, `Want`, `Saving/Debt`). An expense gets its type through `EXPENSE.category_id` (FK, `NOT NULL`), so an expense without a type cannot exist. |
| **REQ-01 (AC-01.2)** — A user has only one budget per month. | Both | `BudgetService` first calls `get_budget(user_id, month, year)`. If a budget already exists, it returns the existing budget for editing instead of creating a new one. In the database: `UNIQUE (user_id, month, year)` on `BUDGET`. |
| **BR-01** — A budget must have at least one category with an allocated amount. | Component logic | `define_monthly_budget` rejects an empty `allocations` map. The class diagram models `Budget "1" *-- "1..*" CategoryBudget`. A row constraint cannot express a minimum number of child rows, so this rule cannot be a database constraint. |
| **BR-04** — The system provides default categories, and the user can add and remove their own; names do not repeat for the same user. | Both | Default categories are copied to each user upon registration with `is_custom = false`. `BudgetRegister` checks active names before `add_expense_category`. `RemoveCategory` only disables user-owned custom categories by setting `is_active = false`. PostgreSQL enforces the partial unique index `UNIQUE (user_id, name) WHERE is_active`. |
| **REQ-02** — An expense must have amount, date, payment method, category and type. | Both | `RegisterExpense` returns `status: Rejected, error: InvalidData` when a field is missing (Contract §3). In the database: `NOT NULL` on `user_id`, `category_id`, `paymethod_id`, `amount_cop` and `date`, plus FKs to existing records. |
| The amount of an expense is greater than zero. | Both | Precondition of `register_expense`: an amount of COP 0 or negative is rejected (testable example in §3). In the database: `CHECK (amount_cop > 0)` on `EXPENSE`. |
| **BR-02** — An expense that exceeds its category's limit is still recorded; the system only alerts the user. | Component logic (on purpose, no data constraint) | The Balance Manager runs `verify_category_limit` **after** `save` and returns `alert=Overrun` without rolling back. There is deliberately **no** constraint comparing the sum of expenses with `allocated_amount`, because such a constraint would block valid transactions. |
| A category without a budget limit does not generate an alert. | Component logic | When there is no `CATEGORY_BUDGET` row for the category in that month, the Balance Manager returns `is_overrun=False, alert=None` (REQ-02, exception flow). |
| **Need-01** — Each user only sees and changes their own financial data. | Both | `BUDGET`, `CATEGORY`, `PAYMETHOD`, `EXPENSE` and `INCOME` have `user_id` as an FK, `NOT NULL`. Every component filters by the authenticated `user_id` it receives from User Management. Transaction Management checks that the referenced `category_id` and `paymethod_id` belong to the same user, using `get_categories(user_id)` and the payment-method validation capability. A simple FK cannot guarantee this. |
| **REQ-11** — Financial records are never physically deleted (history is preserved). | Both | `RemoveExpense` and `RemoveIncome` only change `record_state` to `Deleted` and never issue `DELETE`. Categories and payment methods are deactivated with `is_active = false`, never physically deleted. In the database: `record_state` is a `NOT NULL` enum (`Active`/`Deleted` for `EXPENSE`; `Scheduled`/`Received`/`Deleted` for `INCOME`). The Balance Manager only counts `Active` expenses and `Received` incomes. |
| **BR-03** — An income can be recorded whether or not it has been received. | Both | `ProgramIncome` stores it as `Scheduled` with `expected_date`, and `RegisterIncome` as `Received` with `actual_date`. In the database: `expected_date` is `NOT NULL`, `actual_date` is nullable, and `CHECK (record_state <> 'Received' OR actual_date IS NOT NULL)`. |
| The amount of an income is greater than zero. | Both | `RegisterIncome` and `ProgramIncome` reject zero or negative amounts with `status: Rejected, error: InvalidData`. In the database: `CHECK (amount_cop > 0)` on `INCOME`. |
| User accounts are unique, and passwords are never stored in plain text. | Both | User Management checks the email and hashes the password before persisting. In the database: `USER.email` is `UNIQUE NOT NULL`, and only `password_hash` is stored. |
| Balances are not stored; they are always derived from transactions (ADR-0006). | Component logic | The Balance Manager recalculates them on demand from the transactions. There is no balance column, so no stored value can drift from the actual transactions. |

---

## 3. Interface Contract

**RegisterExpense** (from diagram 1.2, mapped from `recordExpense(expense)` to `RegisterExpense.register_expense(expense)`):
>

| Element | Specification |
| --- | --- |
| **Operation and purpose** | `register_expense(expense: Expense): RegistrationResult`. Registers a new expense by validating its information, saving it in the financial registry, and checking whether it exceeds the budget limit assigned to its category. |
| **Input** (parameters and types) | `expense: Expense`, **containing**: `user_id: UUID`, `amount_cop: Decimal`, `date: Date`, `paymethod_id: UUID`, `category_id: UUID` (whose `Category.type` provides the expense type: `Need`, `Want`, or `Saving/Debt`). |
| **Output** (successful result and data structure) | Returns a `RegistrationResult` containing `status: Success | Rejected | Failed`, `error: String | None`, and `alert: "Overrun" | None`. |
| **Preconditions** (what the caller must satisfy before invoking) | The caller must provide an `Expense` object containing all required fields. `amount_cop` must be greater than zero, `date` must be valid, and both `paymethod_id` and `category_id` must exist, belong to `user_id`, and be active (`is_active = true`). |
| **Postconditions** (what is guaranteed on successful completion) | The expense is stored in the financial registry with `record_state = "Active"`. Its audit timestamps (`created_at`, `updated_at`) are assigned by the database, not by `RegisterExpense`. The system checks the expense against the category budget of the month given by the expense `date` and returns the appropriate alert. An expense exceeding the budget is still registered successfully; the alert informs the user without blocking the transaction. |
| **Failure outcomes** (each failure, and what state is left after it) | Invalid data: Returns `status: Rejected` and `error: "InvalidData"`. The expense is not stored. Persistence failure: Returns `status: Failed` and `error: "StorageError"`. The expense must not remain partially or inconsistently stored. In both cases, the system communicates the failure to the interface and leaves existing financial records unchanged. |
| **Invariants and side effects** (what must stay true, what may change) | Existing financial records must remain consistent, and an expense must not be duplicated or partially saved. A successful registration creates a new expense record and may trigger an overspending alert. Exceeding the budget does not invalidate the expense or prevent its registration. |

**Testable examples** *(optional but recommended: concrete values make guarantees checkable)*

| Case | Before | Request | Expected |
| --- | --- | --- | --- |
| Valid expense within budget | Category budget: COP 500,000. No expense with this ID exists | Record an expense of $100,000 COP | `status: Success, alert: None`. The expense is stored successfully |
| Valid expense exceeding budget | Category budget: COP 500,000. Existing expenses total COP 450,000 | Record an expense of $100,000 COP | `status: Success, alert: Overrun`. The expense is stored, and the interface displays an overspending alert |
| Invalid expense amount | No new expense has been stored | Record an expense of $0 COP | `status: Rejected, error: InvalidData`. No expense is stored |
| Missing required information | No new expense has been stored | Record an expense without specifying the payment method | `status: Rejected, error: InvalidData`. The interface displays a validation error |
| Persistence failure | The registry is unavailable or the save operation fails | Submit a valid expense | `status: Failed, error: StorageError`. No partial expense record remains |

---

## 4. Cross-Consistency & Changes to Deliverable 1

| Check | Result |
| --- | --- |
| Every participant in a sequence diagram is an actor, a component, a class or an external system from Deliverable 1 | The participants in both sequence diagrams (`User`, `Web App`, `BudgetService`, `BudgetRegister`, `Budget`, `DefineBudget`, `Transaction Management`, `Balance Manager`, and `Finance Repository` / `FinancialRegistryRepository`) correspond directly to actors, components, and classes defined in Deliverable 1. |
| Every message corresponds to a capability, operation or contract | The messages in diagram 1.1 (`define_monthly_budget`, `get_budget`, `get_categories`, `add_or_update_category_limit`, `define_budget`, `save`) and diagram 1.2 (`submitExpense`, `recordExpense` / `register_expense`, `save`, `verify_category_limit`) correspond directly to Deliverable 1 operations and capabilities. |
| Every entity or document type is reflected in the class diagrams, or the reason it is not is stated | `Budget`, `CategoryBudget`, `Category`, `Expense`, and `Income` are explicitly modeled in Deliverable 1 class diagrams. `USER` and `PAYMETHOD` are persisted in the ER data model (`User Management` and `Account & Payment Method Manager`) and referenced via `user_id` and `paymethod_id` FKs in `Expense`, `Income`, and `Budget`. |
| Every persisted information element has exactly one authoritative owner | Responsibility for maintaining information is distributed according to Section 2.3: `Transaction Management` owns `EXPENSE` and `INCOME`; `Budget Management` owns `BUDGET`, `CATEGORY_BUDGET`, and `CATEGORY`; `Account & Payment Method Manager` owns `PAYMETHOD`; `User Management` owns `USER`. |
| The contract agrees with the sequence diagram and with the data model (same behavior in all three views) | The `register_expense(expense)` contract aligns with diagram 1.2 and the ER model: it validates required fields (`amount_cop > 0`, valid `category_id` and `paymethod_id`), persists via `Finance Repository`, and verifies category limits via `Balance Manager` (`BR-02`), returning `RegistrationResult`. All identifiers, monetary types (`Decimal`/`numeric`), and naming conventions (`snake_case` methods, `PascalCase` classes) are standardized across Deliverable 1 and Deliverable 2. |
| Added the expense `date` to `BalanceManager.verify_category_limit(user_id, category_id, amount_cop, date)` | — (Deliverable 2 §1.2 only) | The date selects the budget month and the period to sum; without it the Balance Manager could compare an expense against the wrong month. |
| Audit timestamps (`created_at`, `updated_at`) are assigned by the database, not by the action classes | §3.4 (step 5 of `register_expense`) | Single source of truth for timestamps; matches the `Finance Repository` contract. |

### Changes to Deliverable 1 (30/11/2026)

| Change | Deliverable 1 Section(s) Updated | Reason |
| :--- | :--- | :--- |
| Replaced `Integer` and `Double` monetary types with `Decimal` (`NUMERIC(14, 2)` in PostgreSQL) | §3.2 (`Expense`, `Income`, `Budget`, `CategoryBudget`) | Ensures exact COP monetary precision per `ADR-0001` & `ADR-0002`. |
| Unified income action classes to return `RegistrationResult` | §3.2, §5 (Decision B) | Aligns expense and income error/validation contracts. |
| Added `is_active: Boolean` and non-null `user_id` to `Category`; updated `RemoveCategory` to soft-deactivation | §3.2, §3.3, §3.4 | Preserves historical expenses while copying default categories per user (`is_custom = false`). |
| Updated `DefineBudget.define_budget` signature to accept `allocations` and return `List<CategoryBudget>` | §3.2 | Enables saving `Budget` and `CategoryBudget` entries in a single `save_all` flush (`BR-01`). |
| Standardized all class, method, and attribute names to English and `snake_case` | §3.2, §3.3, §3.4, §5 (Decision B), §6 | Enforces `naming_convention.md` and eliminates Spanish/English mismatches. |
| Added `Budget.__init__` and `RegistrationResult` explicitly to Class Diagrams | §3.2 | Resolves missing symbol references from Deliverable 2 sequence diagrams. |

---

## 5. Open Questions

### Resolved (30/11/2026)

| Question | Resolution |
| :--- | :--- |
| What happens to the expenses of a category the user deletes? | Categories are never physically deleted (`RemoveCategory` sets `is_active = false`). Hidden from future budgets/expenses while historical expenses retain their `category_id`. |
| Must an income be greater than zero? | Yes. `RegisterIncome` and `ProgramIncome` reject amounts `<= 0` with `Rejected` / `InvalidData`, backed by `CHECK (amount_cop > 0)` in PostgreSQL. |
| What happens to expenses if a payment method is deleted? | Payment methods are deactivated with `is_active = false` and never physically deleted, so past expenses retain their `paymethod_id`. |

### Still Open

> How should a user account deletion be handled (cascading soft-deletion vs anonymization vs hard delete)?

---

## 6. Consistency Checklist

- [x] Two use cases from the project, each traceable to a Use Case written in the requirements.
- [x] Each sequence diagram shows the main flow and at least one alternative or exception flow.
- [x] No business behavior is invented: anything unspecified is marked as an assumption or Open Question.
- [x] Section 2.1 explains what is NOT persisted as well as what is.
- [x] The data model has identifiers, relationships and constraints, not only boxes.
- [x] Every piece of principal information has one authoritative owner, and consumers are listed (Section 2.3).
- [x] The contract defines input, output, preconditions, postconditions and failure outcomes.
- [x] Sequence, data model and contract describe the same behavior.
- [x] Diagrams render correctly on GitHub (or the exported images are embedded).
