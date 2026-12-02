# UN-Budget — Entity-Relationship Diagram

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