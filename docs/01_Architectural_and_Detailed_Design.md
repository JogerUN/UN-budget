<!--
HOW TO USE THIS TEMPLATE
------------------------
1. Copy this file to docs/design/01_Architectural_and_Detailed_Design.md in your team repository.
2. This is v1.0 of work you already started: your Class 11 "Architectural Hypothesis v0.1"
   and your Class 12 "Detailed Design v0.1". Extend them to your whole system. Do not restart.
3. Use YOUR project. Generic examples (e-commerce, food delivery, banking, library) are
   only reference material and cannot be submitted as project artifacts.
4. Fill in every section. If something genuinely does not apply, write "N/A: reason".
   Never invent content to fill a blank.
5. Every diagram needs the table or argument that explains it. A diagram records design
   decisions. It does not create them.
6. Diagrams: Mermaid is preferred because it renders on GitHub. PlantUML or another tool is
   accepted if the exported image is committed and embedded in this file.
   Optionally, also add a JPG of each diagram in docs/design/diagrams/ (the Markdown prevails if they differ).
7. Read Design_Deliverable_1_Example.md for the expected level of detail. Do not copy it.
-->

# UN-Budget  — Architectural & Detailed Design v1.0

| | |
| --- | --- |
| **Team** | UN-budget / Grupo 5 - Ingesoft I|  
| **Members** | David Esteban Sainea Rubio, sabenitez, Kevin Florez, Miguel Angel Guativa Archila, Joger Ivan Munoz Duenas |
| **Status** | Approved |
| **Date** | 19/10/2026 October 19th, 2026 |
| **Inputs** | `docs/requirements/`, Architectural Hypothesis v0.1 (Class 11), Detailed Design v0.1 (Class 12) |

---

## 1. System Overview & Design Drivers

### System purpose

> The system is intended to provide the end user with a digital platform where they will be able to manage their personal finances by tracking expenses against monthly personal budgets, which are divided into several categories. Moreover, the application will create reports for the user to visualize their financial health, so that they can make informed decisions based on their balance.

**Requirements that shape the structure** *(the ones that most influence the design, not all of them)*

| Requirement / Use Case ID | Why it shapes the structure | Quality attribute, constraint or business rule involved |
| --- | --- | --- |
| REQ-01 | It provides the system with the necessary capabilitities for the user to design their budgets. | BR-01: "For an individual to manage their personal finances, it is necessary to design and create a monthly personal budget." |
| REQ-02 | Tracking an expense is fundamental for the user to know their financial habits. | BR-05: "The user's expenses must be classified into one of three main types: needs, wants and savings (including debt payments or investments), regardless of the category each expense belongs to." |
| REQ-03 | Similar to the REQ-02, but regarding to the user's incomes instead of the expenses. | BR-03: "An income transaction can be recorded regardless of whether or not the end user has already received it." |

---

## 2. Architectural Design

### 2.1 System Context & Boundary

| Outside the system | Type | How the system interacts with it |
|---|---|---|
| End User | Actor | Interacts with the application to create their monthly budget, log manual incomes and expenses, configure payment methods, and analyze the comparative dashboard. |

### 2.2 Components, Responsibilities & Capabilities

![Component Diagram](./images/Component_Diagram.jpg)

```mermaid
flowchart TB
    User(["End User"])

    %% PRESENTATION LAYER
    subgraph Presentation["1. PRESENTATION LAYER — Astro + Bootstrap"]
        direction LR
        WebApp["Web App"]
        DashboardUI["Dashboard UI"]
    end

    %% BUSINESS LOGIC LAYER
    subgraph Logic["2. BUSINESS LOGIC LAYER — FastAPI"]
        direction TB

        subgraph Core["Management Modules"]
            direction LR
            UserMgmt["User Management"]
            BudgetMgmt["Budget Management"]
            PaymethodMgmt["Account & Payment Method Manager"]
            TxMgmt["Transaction Management"]
        end

        BalanceMgr["Balance Manager (ADR-0006)"]

        %% Internal business dependencies
        TxMgmt -.->|"get_categories(user_id)"| BudgetMgmt
        TxMgmt -.->|"validate_paymethod(user_id, paymethod_id)"| PaymethodMgmt
        TxMgmt -.->|"verify_category_limit(user_id, category_id, amount_cop)"| BalanceMgr
    end

    %% DATA ACCESS LAYER
    subgraph Data["3. DATA ACCESS LAYER — PostgreSQL"]
        direction LR
        UserRepo[("User Repository")]
        FinanceRepo[("Finance Repository")]
    end

    %% USER INTERACTIONS
    User --> WebApp
    User --> DashboardUI

    %% PRESENTATION TO BUSINESS LOGIC
    WebApp --> UserMgmt
    WebApp --> BudgetMgmt
    WebApp --> PaymethodMgmt
    WebApp --> TxMgmt
    DashboardUI --> BalanceMgr

    %% BUSINESS LOGIC TO DATA ACCESS
    UserMgmt --> UserRepo
    BudgetMgmt --> FinanceRepo
    PaymethodMgmt --> FinanceRepo
    TxMgmt --> FinanceRepo
    BalanceMgr --> FinanceRepo

    %% STYLING
    classDef presentation fill:#DCEBFA,stroke:#3976B9,color:#163A5C,stroke-width:1.5px
    classDef business fill:#E2F2E8,stroke:#39865A,color:#174D30,stroke-width:1.5px
    classDef balance fill:#FFF0D5,stroke:#C58A25,color:#704A0A,stroke-width:2px
    classDef data fill:#EAE2F5,stroke:#7955A3,color:#422D61,stroke-width:1.5px

    class WebApp,DashboardUI presentation
    class UserMgmt,BudgetMgmt,PaymethodMgmt,TxMgmt business
    class BalanceMgr balance
    class UserRepo,FinanceRepo data
```

| Component | Main Responsibility | Requirements / Use Cases Supported | Provided Capabilities | Required Capabilities | Main Dependencies |
| --- | --- | --- | --- | --- | --- |
| Web App | Provides the responsive interface for the user to input financial data from a mobile device or PC. | REQ-01, REQ-02, REQ-03, REQ-04, REQ-05, REQ-07, REQ-08 | User management, transaction registration, and budget configuration interface | UI-to-Logic integration services | Logic Layer |
| Dashboard UI | Presents the interactive visual panel and visually notifies about cost overruns. | REQ-04, REQ-06 | Comparative budget, balances, and trend visualization interface | Metrics & historical data analysis services | Logic Layer |
| Balance Manager | Cross-references actual data against the budget to calculate deviations and alerts. | REQ-04, REQ-06 | Budget execution calculation and alerts on overruns | Logic-to-Data integration services | Data Layer |
| User Management | Manages user identity to ensure everyone sees only their own finances. | Need-01 | User registration, authentication, and profile updates | Logic-to-Data integration services | Data Layer |
| Budget Management | Applies the rules to create, edit categories, and set monetary limits. | REQ-01, REQ-07 | Creation, categorization, and modification of monthly budgets | Logic-to-Data integration services | Data Layer |
| Account & Payment Method Manager | Administers the creation and modification of money sources (banks or cash). | REQ-05 | Configuration and validation of diverse payment methods and bank accounts | Logic-to-Data integration services | Data Layer |
| Transaction Management | Validates, classifies (Need/Want/Savings), and coordinates the recording of incomes and expenses. | REQ-02, REQ-03, REQ-04 | Logging, classification, and validation of manual and bank transactions | Logic-to-Data integration services | Data Layer |
| Finance Repository | Persists and retrieves budgets, transactions, and accounts, ensuring data integrity. | REQ-11 | Storage, querying, and updating of transactional, account, and budget data | none | none |
| User Repository | Persists and retrieves user credentials and profiles. | Need-01 | Authentication data persistence, user profiles, and session data | none | none |

## 3. Detailed Design

Each component is designed to fulfill the established requirements by clearly defining the responsibility of each class, the process it executes, and the objective it aims to achieve. The design seeks to maintain high cohesion within each module, ensuring that its classes work together in a coordinated manner and share a common purpose. Furthermore, the separation of responsibilities helps maintain an organized, modular, and understandable codebase that is easy to modify and scale, facilitating the addition of new functionalities without significantly affecting the behavior of existing components.

### 3.1 Components selected (at least two)

| Component | Why it was selected (risk, complexity, centrality to the drivers) |
| --- | --- |
| **Transaction Management** | This component is central to the financial integrity of the system, as it manages the creation, modification, and soft deletion of expenses and income records. It must ensure transaction consistency, preserve the history of changes, and prevent the loss of financial information. Additionally, it must handle expense classification by category and facilitate budget monitoring. It must also distinguish between expected and actual dates, allowing transactions to be scheduled and updated without compromising the reliability of the user's financial information. |
| **Budget Management**  | Core domain logic component responsible for coordinating monthly budget planning, applying budget allocation rules in COP, and enforcing custom/preset category operations (BR-01, BR-04, BR-06). Selected due to its central role in processing domain rules and managing budget life cycles. |

## 3.2 Class Diagram(s)

### Transaction Management Class Diagram

```mermaid
classDiagram
    direction TB

    class RegistrationResult {
        +status: ENUM[Success, Rejected, Failed]
        +error: String | None
        +alert: String | None
    }

    class RegisterExpense {
        +register_expense(expense: Expense) RegistrationResult
    }

    class ModifyExpense {
        +modify_expense(new_expense: Expense) RegistrationResult
    }

    class RemoveExpense {
        +remove_expense(expense_id: UUID) RegistrationResult
    }

    class Expense {
        +id: UUID
        -user_id: UUID
        -category_id: UUID
        -paymethod_id: UUID
        -amount_cop: Decimal
        -date: Date
        -record_state: ENUM[Active, Deleted]
        -created_at: DateTime
        -updated_at: DateTime
    }

    class Category {
        +id: UUID
        -user_id: UUID
        -name: String
        -type: ENUM[Need, Want, Saving/Debt]
        -is_custom: Boolean
        -is_active: Boolean
    }

    class RegisterIncome {
        +register_income(income: Income) RegistrationResult
    }

    class ProgramIncome {
        +program_income(income: Income, expected_date: Date) RegistrationResult
    }

    class ModifyIncome {
        +modify_income(modified_income: Income) RegistrationResult
    }

    class RemoveIncome {
        +remove_income(income_id: UUID) RegistrationResult
    }

    class Income {
        +id: UUID
        -user_id: UUID
        -source: String
        -amount_cop: Decimal
        -expected_date: Date
        -actual_date: Date | None
        -record_state: ENUM[Scheduled, Received, Deleted]
        -created_at: DateTime
        -updated_at: DateTime
    }

    RegisterExpense --> Expense : registers
    RegisterExpense ..> RegistrationResult : returns
    ModifyExpense --> Expense : modifies
    ModifyExpense ..> RegistrationResult : returns
    RemoveExpense --> Expense : soft deletes
    RemoveExpense ..> RegistrationResult : returns

    Expense "*" --> "1" Category : belongs to

    RegisterIncome --> Income : registers
    ProgramIncome --> Income : schedules
    ModifyIncome --> Income : modifies
    RemoveIncome --> Income : soft deletes
```

### Budget Management Class Diagram

```mermaid
classDiagram
    direction TB

    class BudgetService {
        -budget_repository: FinancialRegistryRepository
        -budget_register: BudgetRegister
        +define_monthly_budget(user_id: UUID, month: Int, year: Int, allocations: Map~UUID, Decimal~) Budget
        +get_budget(user_id: UUID, month: Int, year: Int) Budget | None
    }

    class Budget {
        -id: UUID
        -user_id: UUID
        -month: Int
        -year: Int
        -currency: String
        -created_at: DateTime
        +__init__(user_id: UUID, month: Int, year: Int, currency: String = "COP")
        +add_or_update_category_limit(category: Category, amount: Decimal) Void
        +get_total_budgeted() Decimal
    }

    class BudgetRegister {
        -category_repository: FinancialRegistryRepository
        +add_expense_category(user_id: UUID, name: String, type: CategoryType) Category
        +remove_expense_category(user_id: UUID, category_id: UUID) Boolean
        +get_categories(user_id: UUID) List~Category~
    }

    class CategoryBudget {
        -id: UUID
        -budget_id: UUID
        -category_id: UUID
        -allocated_amount: Decimal
        +get_allocated_amount() Decimal
        +set_allocated_amount(amount: Decimal) Void
    }

    class Category {
        -id: UUID
        -user_id: UUID
        -name: String
        -type: CategoryType
        -is_custom: Boolean
        -is_active: Boolean
        +get_category_id() UUID
        +get_name() String
    }

    class DefineBudget {
        +define_budget(budget: Budget, allocations: Map~UUID, Decimal~) List~CategoryBudget~
    }

    class ModifyBudget {
        +modify_budget(budget: Budget) Boolean
    }

    class RemoveBudget {
        +remove_budget(budget_id: UUID) Boolean
    }

    class AddCategory {
        +add_category(category: Category) Boolean
    }

    class ModifyCategory {
        +modify_category(category: Category) Boolean
    }

    class RemoveCategory {
        +remove_category(category_id: UUID) Boolean
    }

    BudgetService --> "0..*" Budget : manages
    BudgetService --> "1" BudgetRegister : validates categories
    BudgetService ..> DefineBudget : delegates creation
    BudgetService ..> ModifyBudget : delegates update
    BudgetService ..> RemoveBudget : delegates removal
    Budget "1" *-- "1..*" CategoryBudget : contains
    CategoryBudget --> "1" Category : references

    BudgetRegister ..> AddCategory : delegates creation
    BudgetRegister ..> ModifyCategory : delegates update
    BudgetRegister ..> RemoveCategory : delegates removal
    AddCategory --> Category : creates
    ModifyCategory --> Category : modifies
    RemoveCategory --> Category : deletes
```

## 3.3 Class Responsibilities

| Class | Component it belongs to | Responsibility | Key collaborators |
| --- | --- | --- | --- |
| `RegistrationResult` | Transaction Management | Value object encapsulating operation outcome (`status`, `error`, `alert`) | `RegisterExpense`, `ModifyExpense`, `RemoveExpense` |
| `RegisterExpense` | Transaction Management | Validates and coordinates the registration of a new expense and triggers overrun verification | `Expense`, `Category`, `Balance Manager`, `Finance Repository` |
| `ModifyExpense` | Transaction Management | Coordinates modifications to the information of an existing expense | `Expense`, `Category` |
| `RemoveExpense` | Transaction Management | Performs the soft deletion of an expense (`record_state = Deleted`) while preserving its history | `Expense` |
| `Expense` | Transaction Management | Maintains the expense information, its state, and its audit timestamps | `Category`, `PayMethod` |
| `Category` | Budget Management / Transaction Management | Shared entity representing the expense category (`Need`, `Want`, `Saving/Debt`) with `is_custom` and `is_active` flags. Default categories are copied per user on registration (`is_custom = false`). `Expense` derives its type from `Category.type`. | `Expense`, `CategoryBudget` |
| `RegisterIncome` | Transaction Management | Validates and coordinates the registration of a received income record | `Income` |
| `ProgramIncome` | Transaction Management | Sets the expected date of a scheduled income record without confusing it with its actual date | `Income` |
| `ModifyIncome` | Transaction Management | Coordinates modifications to the information of an existing income record | `Income` |
| `RemoveIncome` | Transaction Management | Performs the soft deletion of an income record while preserving its history | `Income` |
| `Income` | Transaction Management | Maintains the income information, its source, expected and actual dates, state, and audit timestamps | `Finance Repository` |
| `BudgetService` | Budget Management | Entry point service that coordinates monthly budget creation, delegation of category validation, and retrieval of user budgets | `BudgetRegister`, `Budget`, `Finance Repository` |
| `BudgetRegister` | Budget Management | Handles category administration, including adding, removing, and retrieving expense categories | `Finance Repository`, `Category` |
| `Budget` | Budget Management | Root domain entity representing a user's monthly budget in COP | `CategoryBudget` |
| `CategoryBudget` | Budget Management | Domain entity encapsulating the monetary limit allocated to a specific category within a budget | `Budget`, `Category` |
| `DefineBudget` | Budget Management | Action class executing the creation logic for defining a new budget allocation | `Budget`, `CategoryBudget` |
| `ModifyBudget` | Budget Management | Action class executing modifications on existing budget category allocations | `Budget`, `CategoryBudget` |
| `RemoveBudget` | Budget Management | Action class executing the deletion or inactivation of a budget record | `Budget`, `CategoryBudget` |
| `AddCategory` | Budget Management | Action class executing the registration of a new expense category | `Category` |
| `ModifyCategory` | Budget Management | Action class executing modifications to an existing expense category | `Category` |
| `RemoveCategory` | Budget Management | Action class executing logical deactivation (`is_active = false`) of a custom category; hidden from future expenses/budgets while historical expenses retain it | `Category` |

---

## 3.4 Behavior of one key operation

```text
Operation: RegisterExpense.register_expense(expense: Expense): RegistrationResult
-> This operation is critical because the accurate registration of expenses and non-blocking budget overrun detection directly ensure the financial integrity of the system.

Behavior flow:

        // 1. Receive the expense information
        Receive expense

        // 2. Validate required fields and positive amount in COP
        If any required field (user_id, category_id, paymethod_id, amount_cop, date) is missing
           OR expense.amount_cop <= 0 Then
            Return RegistrationResult(status="Rejected", error="InvalidData", alert=None)
        EndIf

        // 3. Validate the associated category and payment method exist, belong to the user, and are active
        If category_id does not exist OR category.user_id != expense.user_id OR category.is_active == false Then
            Return RegistrationResult(status="Rejected", error="InvalidData", alert=None)
        EndIf
        If paymethod_id does not exist OR paymethod.user_id != expense.user_id OR paymethod.is_active == false Then
            Return RegistrationResult(status="Rejected", error="InvalidData", alert=None)
        EndIf

        // 4. Assign initial state and audit timestamps
        expense.record_state <- "Active"
        expense.created_at <- CurrentTimestamp()
        expense.updated_at <- CurrentTimestamp()

        // 5. Persist the expense in the Finance Repository
        Try
            saved_expense <- FinancialRegistryRepository.save(expense)
        Catch DuplicateError / ConstraintViolationError / ReferenceNotFoundError
            Return RegistrationResult(status="Rejected", error="InvalidData", alert=None)
        Catch StorageError
            Return RegistrationResult(status="Failed", error="StorageError", alert=None)
        EndTry

        // 6. Verify category budget limit via Balance Manager (non-blocking per BR-02)
        limit_status <- BalanceManager.verify_category_limit(
            expense.user_id,
            expense.category_id,
            expense.amount_cop
        )

        // 7. Confirm successful registration with optional overrun alert
        If limit_status.is_overrun == true Then
            Return RegistrationResult(status="Success", error=None, alert="Overrun")
        EndIf

        Return RegistrationResult(status="Success", error=None, alert=None)

Happy-path: The system registers the expense when the provided data is valid,
persists its record with audit timestamps, checks the category budget limit, and
returns status="Success" (with alert="Overrun" if exceeded, or alert=None otherwise).

Non-happy-path: If the amount is <= 0, required fields are missing, or the
category is invalid, it returns status="Rejected" with error="InvalidData" without
persisting. If database persistence fails, it returns status="Failed" with
error="StorageError" and leaves existing records unchanged.
```

---

## 4. Design Quality — Cohesion, Coupling, Information Hiding

| Question | Your answer, with evidence from your design |
| --- | --- |
| **Cohesion:** do the responsibilities inside each class or component belong together? | Every component is named according to its unique global responsability. Additionally, each class within each component responds to that responsability. |
| **Coupling:** how far does a change in one element spread? Where are the strongest dependencies? | The architectural diagram shows few, if any, relationships between components within the same layer, but more relationships across layers, with communication that follows a logical flow and avoids tight coupling. |
| **Information hiding:** | It is mandatory to hide from the end user the logical flow the system will follow in order to store and retrieve data within the database and its schemas. The operations of each class must also remain hidden. The end user does not need to know how the system executes these tasks and the application could be vulnerable if the end user can gain access to this information. |

**At least one real finding and what you changed or would change:**
> The first draft of the class diagram designed by the team did not satisfy the guidelines given by the professor, since it had low cohesion. For that reason, the team redesigned it to ensure that every class in each component of the system has a single responsibility. As a result, the final diagram shows a modular structure with a considerable number of small but well-defined classes.

---

## 5. Design Decisions & Decision Record

Two decisions are required: one architectural (Class 11 level) and one detailed-design (Class 12 level). Avoid "it is best practice", "it scales" or "it is cleaner" without project evidence.

### Decision A — Architectural

| **Section** | **Details** |
| --- | --- |
| **Context** | Under the requirements established in **REQ-06** (*Comparative Analysis and Visualization - Dashboard*), the system must provide processed financial summaries to generate and render the various dashboard charts. This information originates from the finance repository; however, the presentation layer (UI) must not perform these aggregation and calculation operations. In addition, **REQ-04** and business rule **BR-02** require detecting and warning about budget overruns without blocking valid transaction. Finally, **REQ-11** demands accounting data integrity. |
| **Decision** | We decided to create an isolated component **(Balance & Metrics Calculator)** responsible for retrieving raw persistent financial data from the repository, modeling it, and computing the financial metrics consumed by the dashboard. This prevents the UI from executing domain calculations and eliminates logic duplication and data inconsistencies. |
| **Rationale** | **Consistency:** Centralizing metric calculations in a dedicated component relieves the UI of responsibilities outside its scope, establishing a single, purpose-built location to enforce calculation rules.<br><br>**Integrity and Performance:** Instead of transmitting hundreds of individual transactions to the browser, the system aggregates them on the server and returns only the consolidated values and structures needed by the charts.<br><br>**Persistence Isolation:** Schema changes or structural adjustments within the persistence engine (PostgreSQL) remain isolated in the repository and do not affect the dashboard interface. |
| **Trade-off accepted** | **Transformation Overhead and Intermediate Latency:** An obligatory intermediate hop is introduced between the presentation layer and the repositories, requiring explicit Data Transfer Objects (DTOs) and mappers to translate transactional entities into chart-ready summaries.<br><br>**Rejected Alternative:** We rejected allowing `Dashboard UI` to query transactions directly and calculate balances within the client browser. Although that alternative would have reduced initial backend development effort, it exposed the system to calculation errors in the client. |

### Decision B — Detailed design

| | |
| --- | --- |
| **Context** | Within the `Transaction Management` component, the system must support distinct operations for financial entries, including recording immediate expenses (**REQ-02**), logging actual incomes, and scheduling expected future incomes (**REQ-03**, **BR-03**). Each operation carries distinct validation rules, lifecycle conditions, and data integrity constraints (**REQ-11**). We needed to structure the internal classes of this component without bundling unrelated transactional behaviors into monolithic controllers. |
| **Decision** | We decompose the operation logic into granular, single-purpose action classes (`RegisterExpense`, `ModifyExpense`, `RemoveExpense` for expenses; `RegisterIncome`, `ProgramIncome`, `ModifyIncome`, `RemoveIncome` for incomes), each exposing a dedicated execution method over the domain entities (`Expense` and `Income`). |
| **Rationale** | **Cohesion & Single Responsibility:** Each class encapsulates the validation logic and business rules of exactly one operation. For example, `ProgramIncome` manages future dates and `Scheduled` states independently from standard income logging, preventing regression bugs across unrelated flows.<br><br>**Fault & Change Isolation:** Modifying how expenses are updated or adding new pre-conditions to deletion does not touch or recompile the registration pipeline.<br><br>**Targeted Unit Testing:** Unit tests target individual operation classes in complete isolation with minimal fixture setup, directly verifying `RegistrationResult` outcomes without initializing unneeded dependencies. |
| **Trade-off accepted** | **Class Proliferation (Higher Artifact Count):** Splitting lifecycle operations generates seven specialized classes instead of two unified handlers, increasing boilerplate code, file count, and dependency injection wiring overhead in the application container. <br><br>**Rejected Alternative:** We rejected consolidating all expense and income methods into centralized `ExpenseManager` and `IncomeManager` classes. While grouping them into two classes required fewer files, it produced low cohesion by accumulating multiple diverging reasons to change within a single class, violating information hiding and increasing the risk that a modification to update or deletion logic could inadvertently break the core registration flow. |

### ADR

<!--At least one of the two decisions above must also be recorded as an ADR (use `Plantilla_ADR_Nygard`) in `docs/decisions/`. -->
The **Decision A — Architectural** has been recorded as an ADR named *(ADR-0006-dedicated-component-(Balance & Metrics Calculator))*

**ADR file:** `docs/decisions/ADR-0006-dedicated-component-(Balance & Metrics Calculator).md` — records Decision [A].

---

## 6. Traceability

| Requirement ID | Use Case | Component(s) | Class(es) |
| --- | --- | --- | --- |
| REQ-01 | *Attached to the REQ-01 document in requirements folder, at section 4.3* | Budget Management | `BudgetService`, `BudgetRegister`, `Budget`, `CategoryBudget`, `Category`, `DefineBudget`, `ModifyBudget`, `RemoveBudget`, `AddCategory`, `ModifyCategory`, `RemoveCategory` |
| REQ-02 | *Attached to the REQ-02 document in requirements folder, at section 4.3* | Transaction Management, Balance Manager | `RegisterExpense`, `ModifyExpense`, `RemoveExpense`, `Expense`, `Category`, `RegistrationResult` |
| REQ-03 | *Its Use Case has not been defined yet* | Transaction Management | `RegisterIncome`, `ProgramIncome`, `ModifyIncome`, `RemoveIncome`, `Income`, `RegistrationResult` |

*(Every requirement in Section 1 must appear. Every component and class should appear at least once. If an element traces to nothing, ask why it exists.)*

---

## 7. Optional — AI-Assisted Design Reflection

> After a review, Gemini AI recommended that we add labels to the arrows indicating the logical flow between components that were specified within the architectural diagram. Additionally, it suggested an architectural diagram template, which, according to the professor, was excellent. However, the professor considered it better to design a diagram that is easier for the team to understand and explain. Consequently, the team decided to keep the diagram suggested by the AI, although it will not be submitted as part of the assignment.

---

## 8. Consistency Checklist

- [x] Every component in the diagram appears in the responsibilities table, and the other way around.
- [x] Every class belongs to an identifiable component.
- [x] Components are named by responsibility, not technology.
- [x] Nothing inside the system boundary is something you do not control.
- [x] Provided and required capabilities match across components (what one requires, another provides).
- [x] Both decisions name a real cost or limitation, and at least one has an ADR.
- [ ] The traceability table has no empty rows and no orphan components or classes:
    > The row for REQ-03 does not have a use case because this requirement was not covered in previous assignments.
- [x] Diagrams render correctly on GitHub (or the exported images are embedded).
