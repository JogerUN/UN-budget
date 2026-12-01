# Repositories UN-Budget — métodos

`repo = FinancialRegistryRepository(session)` · `users = UserRepository(session)` · ids `UUID` · montos `Decimal` (COP)

## UserRepository

| Método | Parámetros | Retorna |
| --- | --- | --- |
| `get_by_id` | `user_id` | `User \| None` |
| `get_by_email` | `email` | `User \| None` |
| `exists_by_email` | `email` | `bool` |
| `save` | `user` | `User` |

## FinancialRegistryRepository

| Método | Parámetros | Retorna |
| --- | --- | --- |
| `save` | `entity` | la misma entidad |
| `save_all` | `entities` | `list` |

### `repo.budgets`

| Método | Parámetros | Retorna |
| --- | --- | --- |
| `get_by_id` | `budget_id, user_id, *, with_allocations=False` | `Budget \| None` |
| `get_by_period` | `user_id, month, year` | `Budget \| None` |
| `list_by_user` | `user_id, *, year=None` | `list[Budget]` |
| `delete` | `budget` | `None` |

### `repo.category_budgets`

| Método | Parámetros | Retorna |
| --- | --- | --- |
| `get_by_budget_and_category` | `budget_id, category_id` | `CategoryBudget \| None` |
| `list_by_budget` | `budget_id` | `list[CategoryBudget]` |
| `sum_allocated` | `budget_id` | `Decimal` |
| `delete` | `category_budget` | `None` |

### `repo.categories`

| Método | Parámetros | Retorna |
| --- | --- | --- |
| `get_by_id` | `category_id, user_id` | `Category \| None` |
| `get_by_name` | `user_id, name` | `Category \| None` |
| `list_by_user` | `user_id, *, type=None, only_active=True` | `list[Category]` |

### `repo.paymethods`

| Método | Parámetros | Retorna |
| --- | --- | --- |
| `get_by_id` | `paymethod_id, user_id` | `PayMethod \| None` |
| `get_by_name` | `user_id, name` | `PayMethod \| None` |
| `list_by_user` | `user_id, *, only_active=True, type=None` | `list[PayMethod]` |

### `repo.expenses`

| Método | Parámetros | Retorna |
| --- | --- | --- |
| `get_by_id` | `expense_id, user_id` | `Expense \| None` |
| `list_by_user` | `user_id, filters: ExpenseFilters, *, limit=50, offset=0` | `list[Expense]` |
| `count_by_user` | `user_id, filters: ExpenseFilters` | `int` |
| `sum_for_category` | `user_id, category_id, date_from, date_to` | `Decimal` |
| `sum_by_category` | `user_id, date_from, date_to` | `list[CategoryTotal]` |

### `repo.incomes`

| Método | Parámetros | Retorna |
| --- | --- | --- |
| `get_by_id` | `income_id, user_id` | `Income \| None` |
| `list_by_user` | `user_id, filters: IncomeFilters, *, limit=50, offset=0` | `list[Income]` |
| `count_by_user` | `user_id, filters: IncomeFilters` | `int` |
| `sum_received` | `user_id, date_from, date_to` | `Decimal` |
| `sum_scheduled` | `user_id, date_from, date_to` | `Decimal` |

## Reglas para consumir

1. **Sin commit:** los métodos solo hacen `flush`. El commit o rollback lo hace `get_db` al final del request; usen siempre esa dependencia.
2. **No encontrado = `None`:** los `get_*` no lanzan excepción. Comprueben el `None` y decidan si es un 404.
3. **Excepciones de `save`/`save_all`:** `DuplicateError`, `ConstraintViolationError` y `ReferenceNotFoundError` → `Rejected` / `InvalidData`; `StorageError` → `Failed` / `StorageError`.
4. **Borrar = cambiar estado y `save`:** gastos e ingresos → `record_state = Deleted`; categorías y métodos de pago → `is_active = False`. Solo `budgets` y `category_budgets` tienen `delete`.
5. **Siempre pasen el `user_id` autenticado:** los métodos filtran por él; con otro id devuelven `None` o una lista vacía.
6. **Las listas y sumas excluyen lo borrado por defecto:** las sumas de gastos cuentan solo `Active` y las de ingresos solo `Received` (`sum_received`) o `Scheduled` (`sum_scheduled`).
