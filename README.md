# UN-Budget

Aplicación web académica de finanzas personales: el usuario registra sus gastos e ingresos en pesos colombianos (COP) y los compara con un presupuesto mensual dividido por categorías.

**Proyecto de la asignatura Ingeniería de Software I — Universidad Nacional de Colombia, sede Bogotá (2026-II, grupo 2).**

Versión defendida en la Entrega 2: tag [`v1.0-delivery-2`](https://github.com/JogerUN/UN-budget/tree/v1.0-delivery-2) (créelo sobre el commit que incluye este README y `docs/api/openapi.json`: `git tag v1.0-delivery-2 && git push origin v1.0-delivery-2`).

---

## Equipo y responsabilidades

| Integrante | Responsabilidad (arquitectura real) | Entregables principales |
|---|---|---|
| Samuel Benítez | Persistencia (modelos ORM, repositorios) y **coordinación de la demostración integrada** | `src/backend/app/models/`, `src/backend/app/repositories/`, `src/backend/tests/test_*_persistence.py`, `docs/contracts/repositories.md` |
| David Sainea | Lógica de negocio (servicios) | `src/backend/app/services/expenses/`, `src/backend/app/services/incomes/`, `src/backend/app/tests/unit/services/`, `docs/contracts/Transaction Manager.md` |
| Joger Muñoz | Controladores (routers FastAPI) y esquemas HTTP | `src/backend/app/api/v1/`, `src/backend/app/schemas/`, `src/backend/tests/api/`, `docs/contracts/api_endpoints.md` |
| Kevin Flórez | Cliente HTTP del frontend | `src/frontend/src/scripts/transactions-api.js`, `src/frontend/tests/transactions-api.test.js` |
| Miguel Guativa | Interfaz de usuario (gestor de transacciones) | `src/frontend/src/pages/transactions.astro`, `src/frontend/src/components/Transaction*.astro`, `docs/contracts/transaction_manager_ui.md` |

---

## Flujo defendido: REQ-02 — Registro de gastos

- **Requisito:** [`docs/requirements/REQ-02.md`](docs/requirements/REQ-02.md)
- **Regla de negocio:** **BR-02**. Un gasto se registra aunque supere el límite presupuestado de su categoría; en ese caso el sistema no bloquea la operación y devuelve una alerta de sobrecosto (`alert: "Overrun"`).
- **Criterio del flujo principal:** Historia de usuario 3, Escenario 1. Datos válidos que superan el presupuesto de la categoría: el gasto se guarda y se muestra la alerta.
- **Criterio de rechazo:** Historia de usuario 3, Escenario 2. Datos inválidos (por ejemplo `amount_cop <= 0`): se informa el error y no se guarda nada.
- **Endpoint:** `POST /api/v1/expenses` (ver la [documentación de interfaz](docs/api/openapi.json)).

Componentes que cruza el flujo:

```
Navegador (Astro: transactions.astro + TransactionForm)
  → transactions-api.js  (fetch /api/v1/expenses)
  → Nginx (proxy /api → backend:8000)
  → Router FastAPI  (api/v1/endpoints/expenses.py, schemas/expense.py)
  → Servicio  RegisterExpense  (services/expenses/register_expense.py, BR-02)
  → Repositorio  FinancialRegistryRepository / ExpenseRepository  (SQLAlchemy)
  → PostgreSQL
```

Diagramas: [componentes](docs/images/Component_Diagram.jpg) · [secuencia de gastos](docs/images/sequence_diagram_expenses.png) · [modelo de datos](docs/images/02_data_model.jpg).

---

## Estado de la versión defendida

El flujo está integrado de punta a punta en `main`: la interfaz llama a `transactions-api.js`, el router usa `RegisterExpense` mediante `Depends()`, y el servicio persiste con `FinancialRegistryRepository` en PostgreSQL.

| Capa | Estado |
|---|---|
| Interfaz | `transactions.astro` usa el cliente HTTP real. `transactions-mock.js` queda solo como apoyo de desarrollo. |
| Cliente HTTP | Llama a `/api/v1`, que Nginx reenvía al backend. |
| Controlador | `expenses.py` delega en el servicio y traduce el resultado: `Rejected` → 400, `StorageError` → 503, validación → 422. |
| Servicio | `RegisterExpense` aplica BR-02 con `BalanceManager`. |
| Persistencia | `FinancialRegistryRepository` sobre PostgreSQL. |

**Limitaciones declaradas**
- Todavía no hay pantalla de inicio de sesión. Con `AUTH_DEV_FALLBACK=True` (valor por defecto), una petición sin `Authorization` se resuelve al usuario demo `11111111-1111-1111-1111-111111111111`. El backend lo crea al arrancar, junto con sus categorías y medios de pago por defecto. Si la petición trae un token, se verifica de forma estricta.
- En la interfaz, un monto ≤ 0 lo rechaza primero la validación del formulario, sin enviar la petición. El rechazo del backend (`422`) se demuestra desde `/api/docs` o con `curl`, y está cubierto por las pruebas de controlador.
- Las pruebas de controlador reemplazan los servicios por dobles de prueba. La integración real de controlador, servicio y repositorio se verifica con la demostración y con los comandos de la sección 4.

---

## Requisitos previos

- Docker y Docker Compose (opcional, para levantar todo el sistema).
- Python 3.12 o superior.
- Node.js 22.23 o superior.
- Un servidor PostgreSQL. El proyecto usa una base remota; para las pruebas de integración se necesita **otra base, separada de la de desarrollo, cuyo nombre contenga `test`**.

## 1. Preparar los datos de prueba

1. Cree una base de datos de prueba vacía en PostgreSQL, por ejemplo:
   ```sql
   CREATE DATABASE unbudget_test;
   ```
2. Exporte su URL. Las pruebas crean el esquema, insertan sus propios datos (usuario, categorías con límite y medios de pago; ver `src/backend/tests/conftest.py`) y deshacen todo con *rollback* al terminar:
   ```bash
   export TEST_DATABASE_URL="postgresql+psycopg://USUARIO:CLAVE@HOST:PUERTO/unbudget_test"
   ```
   Por seguridad, la ejecución se aborta si la URL no es PostgreSQL, si el nombre de la base no contiene `test` o si apunta a la misma base que `DATABASE_URL`.
3. Para la demostración (base de desarrollo), el backend crea al arrancar el usuario demo con sus categorías y medios de pago. Lo único que falta es un presupuesto con un límite bajo para poder provocar el sobrecosto (ver la sección 4).

## 2. Arrancar el sistema

1. Copie `src/backend/.env.example` a `src/backend/.env` y complete `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_DB`. No suba este archivo al repositorio.
2. Con Docker:
   ```bash
   docker compose up --build
   ```
   Frontend: <http://localhost:40000>. Nginx reenvía `/api` al backend, que no expone puertos hacia afuera.
3. Sin Docker:
   ```bash
   # Backend
   cd src/backend
   python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt -r requirements-dev.txt
   uvicorn app.main:app --reload --port 8000

   # Frontend (en otra terminal)
   cd src/frontend
   npm install
   npm run build
   ```
   El cliente usa rutas relativas (`/api/v1`), así que el frontend necesita un proxy que reenvíe `/api` al backend. Para la demostración integrada use Docker Compose, cuyo Nginx ya hace ese reenvío.
4. Verificación: `GET /health` debe responder `{"status": "ok", "database": "ok"}`. La documentación interactiva queda en `/api/docs` del backend (<http://localhost:8000/api/docs> si se ejecuta sin Docker).

## 3. Reproducir las pruebas

```bash
# Backend: unitarias de servicio, de controlador y de integración (persistencia)
cd src/backend
pytest app/tests tests -v
#  - Con TEST_DATABASE_URL (paso 1): 84 pruebas, todas pasan.
#  - Sin TEST_DATABASE_URL: 79 pasan y las 5 de persistencia se marcan como "skipped".

# Solo las del flujo defendido (REQ-02)
pytest app/tests/unit/services/expenses/test_register_expense.py \
       tests/api/test_transactions_and_budgets.py \
       tests/test_expense_persistence.py -v

# Frontend: cliente HTTP
cd src/frontend
node --test tests/transactions-api.test.js
```

| Responsabilidad | Archivo | Qué verifica |
|---|---|---|
| Persistencia | [`tests/test_expense_persistence.py`](src/backend/tests/test_expense_persistence.py) | Un gasto que supera el límite se guarda y suma al total del mes; un monto inválido se rechaza y la tabla queda sin cambios. |
| Servicio | [`app/tests/unit/services/expenses/test_register_expense.py`](src/backend/app/tests/unit/services/expenses/test_register_expense.py) | Éxito, alerta `Overrun` (BR-02), monto inválido, categoría o medio de pago inexistente, inactivo o de otro usuario, y error de almacenamiento. |
| Controlador | [`tests/api/test_transactions_and_budgets.py`](src/backend/tests/api/test_transactions_and_budgets.py) | Servicios reemplazados por dobles. `201` con `status: Success`; `400` por categoría inexistente; `422` por monto cero o campos extra. Resultado de una corrida: [`docs/testing/api/`](docs/testing/api/pytest_api_results.txt). |
| Frontend | [`tests/transactions-api.test.js`](src/frontend/tests/transactions-api.test.js) | El DTO enviado, la normalización de `Overrun` y la traducción de un `422` a un mensaje legible. |

## 4. Reproducir la demostración integrada

Con el sistema en marcha (`docker compose up --build`, URL base `B=http://localhost:40000`):

```bash
B=http://localhost:40000
# 1. Consultar los catálogos del usuario demo y copiar dos ids
curl -s $B/api/v1/categories      # p. ej. el id de "Alimentación"
curl -s $B/api/v1/paymethods      # p. ej. el id de "Cuenta Bancaria"

# 2. Definir un presupuesto con un límite bajo para esa categoría
curl -s -X POST $B/api/v1/budgets -H 'Content-Type: application/json' \
  -d '{"month":12,"year":2026,"allocations":[{"category_id":"<CAT_ID>","allocated_amount":"100000"}]}'

# 3. Flujo principal: un gasto que supera el límite → 201 con "alert": "Overrun"
curl -s -X POST $B/api/v1/expenses -H 'Content-Type: application/json' \
  -d '{"category_id":"<CAT_ID>","paymethod_id":"<PM_ID>","amount_cop":150000,"date":"2026-12-14"}'

# 4. Rechazo: monto 0 → 422, no se guarda nada
curl -s -X POST $B/api/v1/expenses -H 'Content-Type: application/json' \
  -d '{"category_id":"<CAT_ID>","paymethod_id":"<PM_ID>","amount_cop":0,"date":"2026-12-14"}'

# 5. Verificar el estado: el gasto del paso 3 está y el del paso 4 no
curl -s $B/api/v1/expenses
```

Desde la interfaz (`$B/transactions/`): registre un gasto de "Alimentación" que supere el límite. Verá "Gasto registrado correctamente", el aviso de presupuesto y el gasto en el historial. Si intenta un monto `0`, verá "Ingresa un monto válido mayor a 0." y el historial no cambia. En la pestaña Network de las herramientas de desarrollo se ve `POST /api/v1/expenses → 201` con su cuerpo.

---

## Documentación

- Interfaz (OpenAPI 3.1): [`docs/api/openapi.json`](docs/api/openapi.json). Se genera desde los routers de FastAPI y el contrato [`docs/contracts/api_endpoints.md`](docs/contracts/api_endpoints.md), con ejemplos de éxito y de rechazo para `POST /api/v1/expenses`. Se puede importar en Postman o en Swagger Editor.
- Requisitos: [`docs/requirements/`](docs/requirements/)
- Diseño: [`docs/01_Architectural_and_Detailed_Design.md`](docs/01_Architectural_and_Detailed_Design.md) · [`docs/02_Interaction_and_Data_Design.md`](docs/02_Interaction_and_Data_Design.md) · [`docs/db_diagram.md`](docs/db_diagram.md)
- Decisiones (ADR): [`docs/decisions/`](docs/decisions/)
- Contratos entre capas: [`docs/contracts/`](docs/contracts/)

---

## Uso de asistentes de IA

Declaración de herramientas de IA usadas en el proyecto. Cada integrante puede explicar los archivos del flujo defendido.

| Herramienta | Dónde | Para qué |
|---|---|---|
| Claude (Anthropic) | `README.md`, `docs/api/openapi.json`, presentación de la Entrega 2 | Redactar este README, generar el OpenAPI a partir del código y del contrato de API, armar las diapositivas y ensayar la demostración contra PostgreSQL. El equipo revisó el contenido. |
| GitHub Copilot (agente) | Historial de commits (`copilot-swe-agent[bot]`) | Asistencia puntual de código. |

---

## Licencia

[MIT](https://choosealicense.com/licenses/mit/)
