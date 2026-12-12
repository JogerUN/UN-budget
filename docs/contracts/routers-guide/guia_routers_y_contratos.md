# Guía Práctica para Entender e Implementar Routers y Contratos API en UN-Budget

> **Objetivo:** Entender de forma clara, técnica e intuitiva cuál es tu rol con los **Routers y Contratos API**, cómo se conecta tu trabajo con el de **David** (`services`), **Samuel** (`repositories`) y **Kevin** (`frontend`), y qué plan paso a paso debes seguir.

---

## 1. La Analogía del Restaurante (Para entenderlo en 1 minuto)

Imagina que **UN-Budget** es un restaurante:

1. **Kevin (Frontend - Astro):** Es el **cliente sentado en la mesa**. No puede entrar a la cocina ni a la nevera; solo pide cosas usando el **menú** y recibe su plato en la mesa.
2. **Tú — Joger (Routers + Schemas Pydantic):** Eres el **mesero** y el **menú oficial**.
   * **El Menú (Contratos / `schemas/`):** Define exactamente qué puede pedir el cliente (ej. *"Para registrar un gasto necesito: monto > 0, fecha, categoría y método de pago"*) y qué se le va a entregar (*"Te devuelvo el gasto guardado + una alerta si te pasaste del presupuesto"*).
   * **El Mesero (Routers / `api/v1/endpoints/`):** Recibe el pedido HTTP del cliente, verifica rápidamente que el pedido tenga sentido (ej. que el monto sea un número, no texto), se lo pasa a la cocina (**David**), y cuando la cocina termina, le entrega al cliente la respuesta en formato JSON con el código HTTP correcto (`200`, `201`, `400`, `404`, etc.).
3. **David (Services / `services/`):** Es el **chef en la cocina**. Toma el pedido que le pasaste, aplica todas las reglas de negocio (ej. verificar si hay sobrecosto, no permitir dos presupuestos en el mismo mes, validar que la categoría pertenezca al usuario) y coordina qué guardar.
4. **Samuel (Repositories / `repositories/`):** Es el **encargado de la despensa (PostgreSQL)**. Solo saca y guarda ingredientes cuando el chef se lo pide (`docs/contracts/repositories.md`).

> **Resumen en una frase:**  
> Tú **no** programas la lógica de negocio (eso es de David) ni las consultas SQL (eso es de Samuel). Tú defines **las puertas de entrada (URLs/endpoints)** y **el formato exacto de entrada y salida (modelos Pydantic)** para que el frontend de Kevin y los servicios de David hablen exactamente el mismo idioma sin romperse.

---

## 2. ¿Por qué y Para qué existen los Routers y Contratos?

En nuestro proyecto seguimos la arquitectura en capas:

```text
[ Frontend: Kevin ]  ──HTTP JSON──▶  [ Routers + Schemas: Joger ]  ──Python──▶  [ Services: David ]  ──▶  [ Repositories: Samuel ]
  (src/frontend/)                     (api/v1/endpoints/ + schemas/)               (services/)                (repositories/)
```

### ¿Por qué no conectar el Frontend directo a los Services?
1. **El navegador solo habla HTTP y JSON**, mientras que David programa funciones de Python que reciben objetos (`UUID`, `Decimal`, `date`) y pueden devolver `None` o lanzar excepciones. Alguien tiene que traducir HTTP ↔ Python.
2. **Trabajo en paralelo sin bloqueos:** Si tú defines el contrato primero (igual que Samuel definió `repositories.md`), **Kevin** puede empezar a programar las pantallas del frontend sabiendo exactamente qué URL llamar y qué JSON va a recibir, y **David** puede programar sus servicios sabiendo qué datos le vas a entregar y qué debe devolverte.
3. **Validación automática y documentación gratis:** Con FastAPI y Pydantic, apenas defines los modelos y routers, se genera automáticamente la página interactiva `/docs` (Swagger UI) donde todo el equipo puede probar los endpoints sin necesidad de esperar al frontend.

---

## 3. ¿Qué SÍ hace un Router y qué NO hace?

Esta regla te evitará el 90% de los errores en FastAPI:

| El Router SÍ hace (`api/v1/endpoints/`) | El Router NO hace (prohibido aquí) |
| :--- | :--- |
| Define la URL (`@router.post("/expenses")`), método HTTP (`GET`, `POST`, `PATCH`, `DELETE`) y `status_code`. | ❌ NO escribe consultas SQL ni usa `session.query(...)` directamente. |
| Valida que el JSON de entrada cumpla el formato (tipos, `monto > 0`, campos obligatorios) usando **Pydantic (`schemas/`)**. | ❌ NO llama a `FinancialRegistryRepository` directamente (eso lo hace el Service de David). |
| Inyecta la sesión de BD (`db: Session = Depends(get_db)`) y el usuario autenticado (`current_user`) para pasárselos al Service. | ❌ NO contiene reglas de negocio (ej. calcular si hubo overrun o verificar duplicados de presupuesto). |
| Llama a un método del **Service** de David (ej. `RegisterExpense(db).register_expense(...)`). | ❌ NO hace `db.commit()` manual (el `get_db` ya maneja commit/rollback al final de la petición). |
| Traduce el resultado o error del Service a respuestas HTTP (`201 Created`, `400 Bad Request`, `404 Not Found`, `409 Conflict`). | ❌ NO devuelve diccionarios improvisados ni errores `{"error": ...}` con código `200 OK`. |

---

## 4. Los 3 Pilares de tu Trabajo (Basado en `resumen_fastapi_conceptos_1-5.md`)

De la guía de referencia que compartió tu compañero, esto es exactamente lo que vas a usar en **UN-Budget**:

### Pilar A: Los Contratos son Modelos Pydantic (`src/backend/app/schemas/`)
En FastAPI, **el contrato de datos es una clase que hereda de `BaseModel`**. Siempre debes separar los modelos de **entrada** (lo que manda Kevin) de los de **salida** (lo que tú devuelves):

Ejemplo real alineado con nuestro `02_Interaction_and_Data_Design.md` (Registro de Gastos):

```python
# src/backend/app/schemas/expense.py
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

# 1. Lo que ENVÍA el Frontend (Kevin) al crear un gasto (NO incluye id ni user_id ni created_at)
class ExpenseCreate(BaseModel):
    category_id: UUID
    paymethod_id: UUID
    amount_cop: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    date: date

# 2. Cómo se ve un gasto cuando lo DEVUELVE el Backend
class ExpenseRead(BaseModel):
    id: UUID
    category_id: UUID
    paymethod_id: UUID
    amount_cop: Decimal
    date: date
    record_state: Literal["Active", "Deleted"]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# 3. Contrato de respuesta del flujo RegisterExpense (según nuestro Deliverable 02 §3)
class ExpenseRegistrationResponse(BaseModel):
    status: Literal["Success", "Rejected", "Failed"]
    error: str | None = None
    alert: Literal["Overrun"] | None = None
    expense: ExpenseRead | None = None
```

> **¿Por qué esto es tan poderoso?**  
> Si Kevin envía `amount_cop: -500` o falta `category_id`, FastAPI ni siquiera deja entrar la petición al código de David: automáticamente responde `422 Unprocessable Entity` explicando qué campo falló.

### Pilar B: Cómo viajan los datos en la URL (`Path`, `Query`, `Body`)
* **Path Parameter (`{id}`):** Para identificar un recurso específico.  
  Ejemplo: `DELETE /api/v1/expenses/{expense_id}` → `expense_id: UUID`
* **Query Parameter (`?month=11&year=2026`):** Para filtrar, buscar o paginar listas (`GET`).  
  Ejemplo: `GET /api/v1/expenses?date_from=2026-11-01&limit=50&offset=0`
* **Request Body (Pydantic):** Para crear o actualizar datos (`POST`, `PUT`, `PATCH`).  
  Ejemplo: `POST /api/v1/expenses` con el JSON de `ExpenseCreate`.

### Pilar C: Cómo conectas los Routers (`api/v1/endpoints/` → `main.py`)
En nuestro proyecto ya existen las carpetas listas según `ADR-0007`:

```text
src/backend/app/
├── main.py                        ◀── Aquí conectas todos los routers con prefix="/api/v1"
├── api/v1/
│   ├── router.py                  ◀── (Recomendado) Agrupa todos los routers de v1 en un solo lugar
│   └── endpoints/
│       ├── auth.py                ◀── Login / Registro (/api/v1/auth/...)
│       ├── budgets.py             ◀── Presupuestos (/api/v1/budgets/...)
│       ├── categories.py          ◀── Categorías (/api/v1/categories/...)
│       ├── paymethods.py          ◀── Métodos de pago (/api/v1/paymethods/...)
│       ├── expenses.py            ◀── Gastos (/api/v1/expenses/...)
│       ├── incomes.py             ◀── Ingresos (/api/v1/incomes/...)
│       └── balances.py            ◀── Dashboard / Métricas (/api/v1/balances/...)
├── schemas/                       ◀── Tus modelos Pydantic (el contrato)
├── services/                      ◀── Lógica de negocio (David)
└── repositories/                  ◀── Acceso a PostgreSQL (Samuel)
```

> **Nota sobre Nginx (`src/frontend/nginx.conf`):**  
> Nginx ya reenvía todo lo que empiece por `/api` hacia `http://backend:8000`. Así que si registras tus rutas con `prefix="/api/v1"`, cuando Kevin llame desde Astro a `fetch('/api/v1/expenses')`, Nginx lo pasará automáticamente a tu router de FastAPI sin problemas de CORS.

---

## 5. Plan Paso a Paso para Lograrlo

Sigue este orden exacto para evitar retrabajo con tu equipo:

### Paso 1: Crear el documento de Contrato API (`docs/contracts/api_endpoints.md`)
Antes de escribir código Python, haz un archivo igual al `repositories.md` de Samuel pero para los endpoints. Para cada módulo (`budgets`, `categories`, `paymethods`, `expenses`, `incomes`, `balances`, `auth`), define una tabla con:
1. **Método HTTP y Ruta** (ej. `POST /api/v1/expenses`).
2. **Entrada** (Path params, Query params o Schema Pydantic de Body).
3. **Salida Exitosa** (Código HTTP `200`/`201`/`204` + Schema Pydantic de respuesta).
4. **Errores posibles** (`400`/`422` validación, `401` sin sesión, `404` no encontrado, `409` duplicado, `503` error de BD).

### Paso 2: Validar el contrato con David y Kevin (15 min de sincronización)
* **Con Kevin (Frontend):** Confirma que los campos de entrada y salida de cada JSON tienen todo lo que él necesita para pintar sus formularios, tablas y alertas (ej. `alert: "Overrun"` en gastos).
* **Con David (Services):** Confirma qué métodos de servicio va a exponerte él (ej. `RegisterExpense.register_expense(user_id, data)` o `BudgetService.define_monthly_budget(user_id, month, year, allocations)`) y qué retorna o qué excepciones lanza para que tú las conviertas en `HTTPException`.

### Paso 3: Escribir los Schemas Pydantic en `src/backend/app/schemas/`
* Crea un archivo por recurso en `snake_case` (ej. `expense.py`, `budget.py`, `category.py`, `paymethod.py`, `income.py`, `balance.py`).
* Respeta siempre los tipos de `db_diagram.md` y `repositories.md`:
  * IDs → `UUID`
  * Dinero en COP → `Decimal` (con `gt=0` para gastos/ingresos y `ge=0` para presupuestos)
  * Fechas → `date` / `datetime`
  * Enums exactos (`"Need" | "Want" | "Saving/Debt"`, `"Bank" | "Cash" | "Digital Wallet"`, etc.)

### Paso 4: Construir los Routers en `src/backend/app/api/v1/endpoints/`
* Crea cada archivo usando `APIRouter(prefix="/expenses", tags=["Expenses"])`.
* Inyecta `db: Session = Depends(get_db)`.
* *Tip práctico:* Mientras David termina la lógica real de un Service, puedes devolver **datos de prueba (mock)** o llamar a un stub temporal del Service que cumpla exactamente el `response_model`. Así Kevin puede integrar el frontend sin tener que esperar.
* Conecta todos los routers en `src/backend/app/main.py` usando `app.include_router(..., prefix="/api/v1")` (manteniendo `/health` y `/api` del Walking Skeleton intactos mientras migran).

### Paso 5: Probar el Contrato en Swagger (`/docs`) y End-to-End
1. Levanta el proyecto con `docker compose up -d --build`.
2. Entra a `http://localhost/api/v1/...` o expón temporalmente el puerto 8000 para ver `http://localhost:8000/docs`.
3. Prueba cada endpoint con datos válidos e inválidos (ej. `amount_cop = 0`, UUID inexistente) para confirmar que:
   * Los códigos HTTP son los correctos (`201`, `404`, `409`, `422`).
   * El JSON devuelto coincide exactamente con el contrato acordado con Kevin.
