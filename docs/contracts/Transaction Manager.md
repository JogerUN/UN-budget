# UN-Budget — Transaction Manager Business Logic Contracts

**Owner:** David — Business Logic  
**Consumer:** Joger — API / Routers  
**Related documents:**
- `docs/contracts/repositories.md`
- `docs/01_Architectural_and_Detailed_Design.md`
- `docs/02_Interaction_and_Data_Design.md`
- `docs/decisions/naming_convention.md`

**Status:** Draft v0.1

---

## 1. Purpose

This document defines the public contracts exposed by the Transaction Manager business logic layer.

Its purpose is to establish a common interface between the business logic layer and the API layer, allowing the API developer to implement FastAPI endpoints and Pydantic schemas without duplicating business rules.

The Transaction Manager is responsible for managing the lifecycle of expenses and incomes, validating financial transactions, coordinating persistence through the Finance Repository, and returning standardized operation results.

## 2. General Conventions

| Element | Convention |
|---|---|
| Classes | PascalCase |
| Methods and attributes | snake_case |
| Identifiers | UUID |
| Monetary values | Decimal |
| Database monetary representation | NUMERIC(14, 2) |
| Currency | COP |
| Dates | date |
| Operation result | RegistrationResult |

The authenticated `user_id` must be provided by the backend authentication context. The API must never trust an arbitrary `user_id` supplied by the frontend.

## 3. Common Result Contract

All transaction operations return a standardized `RegistrationResult`.

| Attribute | Type | Description |
|---|---|---|
| status | Success / Rejected / Failed | Operation outcome |
| error | str \| None | Error description when applicable |
| alert | str \| None | Business warning, when applicable |

### Possible results

| Status | Error | Alert | Meaning |
|---|---|---|---|
| Success | None | None | Operation completed successfully |
| Success | None | Overrun | Expense registered despite budget overrun |
| Rejected | InvalidData | None | Input or business rule validation failed |
| Failed | StorageError | None | Persistence operation failed |

An `Overrun` is a warning, not a rejection. The expense must remain registered.

## 4. Transaction Manager Operations

### 4.1 Expense Management

#### RegisterExpense

**Purpose:** Validate and register a new expense.

**Method:**
`RegisterExpense.register_expense(expense: Expense, user_id: UUID) -> RegistrationResult`

| Input | Type | Required | Description |
|---|---|---|---|
| amount_cop | Decimal | Yes | Expense amount in COP; must be greater than zero |
| date | date | Yes | Expense date |
| paymethod_id | UUID | Yes | Associated payment method |
| category_id | UUID | Yes | Associated expense category |
| user_id | UUID | Yes | Authenticated user context |

**Business rules:**
- Validate all mandatory fields.
- Validate that the amount is greater than zero.
- Verify that the category exists, belongs to the user and is active.
- Verify that the payment method exists, belongs to the user and is active.
- Obtain the expense classification from `Category.type`.
- Set `record_state = Active`.
- Set audit timestamps.
- Persist the expense through `repo.save(expense)`.
- After successful persistence, request budget verification from Balance Manager.
- Return `Overrun` when the applicable category budget is exceeded.
- Do not reject a valid expense because of a budget overrun.

**Dependencies:**
- `repo.expenses`
- `repo.categories`
- `repo.paymethods`
- Balance Manager

**Result:** `RegistrationResult`

#### ModifyExpense

**Purpose:** Modify an existing expense while preserving ownership and financial integrity.

**Method:**
`ModifyExpense.modify_expense(...) -> RegistrationResult`

**Business rules:**
- Retrieve the expense using its identifier and authenticated user.
- Reject nonexistent or inaccessible expenses.
- Validate the updated information.
- Validate category and payment method ownership and active status when changed.
- Preserve the expense lifecycle and audit information.
- Persist the modification through the Finance Repository.
- Reevaluate the applicable budget when necessary.

**Dependencies:**
- `repo.expenses`
- `repo.categories`
- `repo.paymethods`
- Balance Manager

**Result:** `RegistrationResult`

**Open contract details:** Exact update parameters and partial-update behavior must be agreed upon before implementation.

#### RemoveExpense

**Purpose:** Logically delete an existing expense.

**Method:**
`RemoveExpense.remove_expense(...) -> RegistrationResult`

**Business rules:**
- Retrieve the expense using its identifier and authenticated user.
- Reject nonexistent or inaccessible expenses.
- Change `record_state` to `Deleted`.
- Preserve the original financial record.
- Persist the state change through `repo.save(expense)`.
- Never physically delete the database record.

**Dependencies:**
- `repo.expenses`

**Result:** `RegistrationResult`

**Open contract details:** Exact method parameters and repeated-deletion behavior must be agreed upon.

---

### 4.2 Income Management

#### RegisterIncome

**Purpose:** Register income that has already been received.

**Method:**
`RegisterIncome.register_income(...) -> RegistrationResult`

**Business rules:**
- Validate mandatory income information.
- Validate that the amount is greater than zero.
- Set `record_state = Received`.
- Register the actual receipt date.
- Persist through the Finance Repository.

**Result:** `RegistrationResult`

#### ProgramIncome

**Purpose:** Register an income expected to be received in the future.

**Method:**
`ProgramIncome.program_income(...) -> RegistrationResult`

**Business rules:**
- Validate mandatory income information.
- Validate that the amount is greater than zero.
- Set `record_state = Scheduled`.
- Store the expected receipt date.
- Keep the actual receipt date nullable until the income is received.
- Persist through the Finance Repository.

**Result:** `RegistrationResult`

#### ModifyIncome

**Purpose:** Modify an existing income record.

**Method:**
`ModifyIncome.modify_income(...) -> RegistrationResult`

**Business rules:**
- Retrieve the income using its identifier and authenticated user.
- Validate the updated information.
- Preserve the distinction between expected and actual receipt dates.
- Preserve the valid income lifecycle.
- Persist the changes through the Finance Repository.

**Result:** `RegistrationResult`

#### RemoveIncome

**Purpose:** Logically delete an income record.

**Method:**
`RemoveIncome.remove_income(...) -> RegistrationResult`

**Business rules:**
- Retrieve the income using its identifier and authenticated user.
- Change `record_state` to `Deleted`.
- Preserve the historical record.
- Persist the state change through the Finance Repository.
- Never physically delete the record.

**Result:** `RegistrationResult`

**Note:** Exact input parameters and lifecycle transition rules for income operations must be agreed upon before implementation.

## 5. Repository Dependencies

The Transaction Manager consumes the following repository contracts:

| Repository | Methods consumed |
|---|---|
| `repo.expenses` | `get_by_id`, `list_by_user`, `count_by_user`, `sum_for_category`, `sum_by_category` |
| `repo.incomes` | `get_by_id`, `list_by_user`, `count_by_user`, `sum_received`, `sum_scheduled` |
| `repo.categories` | `get_by_id`, `list_by_user` |
| `repo.paymethods` | `get_by_id`, `list_by_user` |
| Financial Registry | `save`, `save_all` |

The Transaction Manager must use the authenticated `user_id` in all user-specific queries.

## 6. Error Handling and Persistence Rules

Repository exceptions must be interpreted by the business logic layer as follows:

| Repository exception | Business result |
|---|---|
| `DuplicateError` | Rejected / InvalidData |
| `ConstraintViolationError` | Rejected / InvalidData |
| `ReferenceNotFoundError` | Rejected / InvalidData |
| `StorageError` | Failed / StorageError |

Additional rules:

- Repository methods execute `session.flush()`, not `session.commit()`.
- Transaction boundaries are managed by the existing database dependency.
- The business logic layer must not commit directly.
- Persistence failures must not leave partial financial records.
- Existing records must remain unchanged when an operation is rejected.

## 7. API Integration Responsibilities

The API layer is responsible for:

- Defining Pydantic request and response schemas.
- Receiving HTTP requests.
- Obtaining the authenticated user context.
- Invoking the corresponding business logic operation.
- Translating `RegistrationResult` into the agreed HTTP response.
- Returning the operation result to the frontend.

The business logic layer is responsible for:

- Applying all transaction business rules.
- Validating ownership and references.
- Coordinating repositories and other logic components.
- Determining operation outcomes.
- Returning `RegistrationResult`.

The API layer must not duplicate transaction business rules or execute database queries directly.

## 8. Open Contract Decisions

The following details require agreement between Business Logic and API before implementation:

1. Exact input DTOs for expense and income modifications.
2. Exact input DTOs for expense and income deletion.
3. Input fields for registering and scheduling income.
4. Whether expense and income queries are exposed through this delivery and their corresponding filters.
5. HTTP status code mapping for `Success`, `Rejected` and `Failed`.
6. Exact dependency injection and service invocation conventions.

---

**Document purpose:** Establish the interface agreement between David (Business Logic) and Joger (API / Routers) before implementation begins.