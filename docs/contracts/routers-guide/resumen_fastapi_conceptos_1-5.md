# Resumen FastAPI — Conceptos 1 a 5

> Guía de referencia rápida. Cubre: Path/Query Params, Modelos Pydantic, Routers, Manejo de Errores y Base de Datos (SQLite + PostgreSQL).

---

## Instalación base (Ubuntu 24.04)

```bash
sudo apt update
sudo apt install python3-venv python3-pip -y

mkdir mi_proyecto_fastapi && cd mi_proyecto_fastapi
python3 -m venv venv
source venv/bin/activate

pip install "fastapi[standard]"
```

Levantar servidor de desarrollo:

```bash
fastapi dev main.py
```

- `http://127.0.0.1:8000/docs` → Swagger UI (documentación interactiva, probar endpoints ahí)
- `http://127.0.0.1:8000/redoc` → ReDoc

### Estructura de carpetas recomendada (proyecto que crece)

```
mi_proyecto_fastapi/
├── venv/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   └── database.py
│   ├── models/          # tablas SQLAlchemy
│   ├── schemas/         # modelos Pydantic (entrada/salida)
│   ├── routers/         # endpoints agrupados por recurso
│   └── services/        # lógica de negocio
├── tests/
├── .env                 # nunca subir a git
└── requirements.txt
```

Regla práctica: mientras se aprende/prototipa, todo puede vivir junto en `main.py` o en un solo archivo por recurso. Se migra a esta estructura cuando el proyecto empieza a sentirse desordenado (5-6+ endpoints, necesidad de reutilizar schemas entre routers, o al introducir base de datos real).

---

## Concepto 1 — Path y Query Parameters

**Path parameters**: van en la URL, declarados con `{}`.

```python
@app.get("/items/{item_id}")
def read_item(item_id: int):
    return {"item_id": item_id}
```

- FastAPI convierte y valida tipos automáticamente (string de la URL → `int`).
- Regla de orden: rutas fijas (`/users/me`) van **antes** que rutas con parámetros variables (`/users/{user_id}`).
- Restringir a valores cerrados con `Enum`:

```python
from enum import Enum
class ModeloML(str, Enum):
    alexnet = "alexnet"
    resnet = "resnet"

@app.get("/modelos/{nombre_modelo}")
def obtener_modelo(nombre_modelo: ModeloML):
    return {"modelo": nombre_modelo}
```

**Query parameters**: cualquier parámetro de función que no esté en la ruta. Con valor por defecto = opcional; sin valor por defecto = obligatorio.

```python
@app.get("/items/")
def read_items(skip: int = 0, limit: int = 10):
    return {"skip": skip, "limit": limit}
```

**Validaciones extra** con `Query()` / `Path()`:

```python
from fastapi import Query, Path
from typing import Annotated

@app.get("/items/{item_id}")
def read_item(
    item_id: Annotated[int, Path(ge=1)],
    q: Annotated[str | None, Query(min_length=3, max_length=50)] = None,
):
    return {"item_id": item_id, "q": q}
```

**Alias** (nombre externo distinto al nombre de variable en Python):

```python
@app.get("/usuarios/")
def buscar_usuario(user_name: Annotated[str, Query(alias="user-name")]):
    return {"user_name": user_name}
```

| Tipo | ¿Quién define el nombre externo? | ¿Para qué sirve el alias? |
|---|---|---|
| Query | Nombre del parámetro (salvo alias) | Cambiar el nombre en el query string |
| Path | El `{nombre}` en la ruta del decorador | Renombrar la variable interna sin tocar la ruta |
| Body (Pydantic) | Atributo del modelo (salvo alias) | Cambiar la clave del JSON |

**Listas en query params:**

```python
@app.get("/items/")
def read_items(q: Annotated[list[str] | None, Query()] = None):
    return {"q": q}
# /items/?q=uno&q=dos → ["uno", "dos"]
```

---

## Concepto 2 — Modelos Pydantic

Validan y estructuran el **body** de las requests (JSON).

```python
from pydantic import BaseModel, Field

class Item(BaseModel):
    nombre: str = Field(min_length=3, max_length=50)
    precio: float = Field(gt=0)
    descripcion: str | None = None
    en_oferta: bool = False

@app.post("/items/")
def crear_item(item: Item):
    return item
```

FastAPI automáticamente: lee el JSON, valida tipos, convierte tipos compatibles, da autocompletado, y documenta el schema en `/docs`.

**Combinar path + query + body en un mismo endpoint** — FastAPI distingue cada uno según dónde se declaró:

```python
@app.put("/items/{item_id}")
def actualizar_item(item_id: int, item: Item, q: str | None = None):
    ...
```

**Modelos anidados:**

```python
class Imagen(BaseModel):
    url: str

class Item(BaseModel):
    nombre: str
    imagenes: list[Imagen] | None = None
```

**Separar modelo de entrada y de salida** (nunca devolver campos sensibles como password):

```python
class UsuarioEntrada(BaseModel):
    email: str
    password: str

class UsuarioSalida(BaseModel):
    email: str
    id: int

@app.post("/usuarios/", response_model=UsuarioSalida)
def crear_usuario(usuario: UsuarioEntrada):
    return {"email": usuario.email, "id": 1}
```

`response_model` filtra automáticamente la respuesta según ese modelo.

**Claves del diccionario deben coincidir exactamente** con los atributos del modelo, salvo que se use `alias`:

```python
class UsuarioSalida(BaseModel):
    email: str = Field(alias="Correo")
    id: int
    class Config:
        populate_by_name = True
```

**¿Dónde se asigna el ID?** Nunca lo manda el cliente en POST — lo asigna el servidor (base de datos autoincremental, UUID generado en código, o contador en memoria durante prototipado). En GET/PUT el id viaja en la URL (path param), no se modifica vía body.

---

## Concepto 3 — Routers

Dividen los endpoints en módulos por recurso, evitando un `main.py` gigante.

```python
# app/routers/productos.py
from fastapi import APIRouter

router = APIRouter(prefix="/productos", tags=["productos"])

@router.get("/")
def listar_productos():
    ...

@router.post("/")
def crear_producto():
    ...
```

```python
# app/main.py
from fastapi import FastAPI
from app.routers import productos

app = FastAPI()
app.include_router(productos.router)
```

- `prefix` evita repetir la base de la ruta en cada endpoint.
- `tags` agrupa visualmente los endpoints en `/docs`.
- Prefijo global de versión: `app.include_router(productos.router, prefix="/api/v1")`.
- Dependencias compartidas por todo el router: `APIRouter(dependencies=[Depends(verificar_admin)])`.

**Migración desde `main.py`:** crear `app/routers/<recurso>.py`, cambiar `@app.` por `@router.`, agregar `APIRouter(prefix=..., tags=[...])`, e incluirlo en `main.py`.

---

## Concepto 4 — Manejo de errores (`HTTPException`)

Nunca devolver `{"error": "..."}` con status 200 — usar códigos HTTP correctos.

```python
from fastapi import HTTPException, status

@router.get("/{producto_id}", response_model=ProductoSalida)
def obtener_producto(producto_id: int):
    for p in productos_db:
        if p.id == producto_id:
            return p
    raise HTTPException(status_code=404, detail="Producto no encontrado")
```

**Códigos de estado comunes:**

| Código | Significado | Cuándo |
|---|---|---|
| 200 | OK | Éxito general |
| 201 | Created | POST exitoso |
| 204 | No Content | DELETE exitoso (sin body) |
| 400 | Bad Request | Datos inválidos (más allá de Pydantic) |
| 401 | Unauthorized | Falta autenticación |
| 403 | Forbidden | Autenticado pero sin permiso |
| 404 | Not Found | Recurso no existe |
| 409 | Conflict | Ej: email/nombre duplicado |
| 422 | Unprocessable Entity | Falla de validación (automático de Pydantic) |
| 500 | Internal Server Error | Error no controlado |

**Status code personalizado en creación:**

```python
@router.post("/", response_model=ProductoSalida, status_code=status.HTTP_201_CREATED)
def crear_producto(producto: Producto):
    ...
```

**DELETE con 204 (sin body en la respuesta):**

```python
@router.delete("/{producto_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_producto(producto_id: int):
    ...
    return  # sin contenido
```

**Documentar errores posibles en `/docs`:**

```python
@router.get("/{producto_id}", responses={404: {"description": "No encontrado"}})
def obtener_producto(producto_id: int):
    ...
```

**Manejador global de excepciones personalizadas** (útil cuando el mismo error se repite en varios endpoints):

```python
class ProductoNoEncontrado(Exception):
    def __init__(self, producto_id: int):
        self.producto_id = producto_id

@app.exception_handler(ProductoNoEncontrado)
def manejador(request, exc: ProductoNoEncontrado):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=404, content={"detail": f"Producto {exc.producto_id} no encontrado"})
```

---

## Concepto 5 — Base de datos (SQLAlchemy ORM)

### ¿Qué es un ORM?

Mapea **tablas ↔ clases** y **filas ↔ objetos** de Python. Traduce operaciones Python a SQL automáticamente.

**Ventajas:** portabilidad entre motores (SQLite/PostgreSQL/MySQL con el mismo código), protección automática contra SQL injection, relaciones navegables como atributos de Python, migraciones versionadas (Alembic), menos código repetido.

**No reemplaza:** el diseño del schema (normalización, índices, FKs) sigue siendo responsabilidad del desarrollador. Hay que vigilar el problema de "N+1 queries" en relaciones.

**Enfoque recomendado:** *code-first* — el schema se define en las clases Python (única fuente de verdad), y Alembic genera las migraciones SQL a partir de ahí. Herramientas visuales (pgAdmin, DBeaver) se usan para **inspeccionar datos**, no para definir el schema.

**Esquemas:** por defecto todas las tablas van al esquema `public`. Se puede asignar otro con `__table_args__ = {"schema": "nombre"}`, pero para proyectos personales no suele ser necesario.

---

### Instalación (común a ambos motores)

```bash
pip install sqlalchemy
```

---

### Opción A: SQLite (para empezar, sin servidor externo)

**1. Conexión** (`app/core/database.py`):

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

SQLALCHEMY_DATABASE_URL = "sqlite:///./mi_app.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}  # solo necesario en SQLite
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

**2. Modelo de tabla** (`app/models/producto.py`):

```python
from sqlalchemy import Column, Integer, String, Float, Boolean
from app.core.database import Base

class ProductoDB(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(50), nullable=False)
    precio = Column(Float, nullable=False)
    en_oferta = Column(Boolean, default=False)
```

**3. Schemas Pydantic** (`app/schemas/producto.py`):

```python
from pydantic import BaseModel, ConfigDict, Field

class ProductoBase(BaseModel):
    nombre: str = Field(min_length=3, max_length=50)
    precio: float = Field(gt=0)
    en_oferta: bool = False

class ProductoCrear(ProductoBase):
    pass

class ProductoSalida(ProductoBase):
    id: int
    model_config = ConfigDict(from_attributes=True)
```

**4. Crear tablas** (`app/main.py`):

```python
from fastapi import FastAPI
from app.core.database import Base, engine
from app.models import producto

Base.metadata.create_all(bind=engine)
app = FastAPI()
```

**5. Router con CRUD completo:**

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.producto import ProductoDB
from app.schemas.producto import ProductoCrear, ProductoSalida

router = APIRouter(prefix="/productos", tags=["productos"])

@router.get("/", response_model=list[ProductoSalida])
def listar_productos(db: Session = Depends(get_db)):
    return db.query(ProductoDB).all()

@router.get("/{producto_id}", response_model=ProductoSalida)
def obtener_producto(producto_id: int, db: Session = Depends(get_db)):
    producto = db.query(ProductoDB).filter(ProductoDB.id == producto_id).first()
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto

@router.post("/", response_model=ProductoSalida, status_code=status.HTTP_201_CREATED)
def crear_producto(producto: ProductoCrear, db: Session = Depends(get_db)):
    nuevo = ProductoDB(**producto.model_dump())
    db.add(nuevo)
    db.commit()
    db.refresh(nuevo)
    return nuevo

@router.put("/{producto_id}", response_model=ProductoSalida)
def actualizar_producto(producto_id: int, datos: ProductoCrear, db: Session = Depends(get_db)):
    producto = db.query(ProductoDB).filter(ProductoDB.id == producto_id).first()
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    for campo, valor in datos.model_dump().items():
        setattr(producto, campo, valor)
    db.commit()
    db.refresh(producto)
    return producto

@router.delete("/{producto_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_producto(producto_id: int, db: Session = Depends(get_db)):
    producto = db.query(ProductoDB).filter(ProductoDB.id == producto_id).first()
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    db.delete(producto)
    db.commit()
```

---

### Opción B: PostgreSQL (recomendado para proyecto real)

**1. Instalar PostgreSQL en Ubuntu 24.04:**

```bash
sudo apt update
sudo apt install postgresql postgresql-contrib -y
sudo systemctl enable postgresql
sudo systemctl start postgresql
```

**2. Crear usuario y base de datos:**

```bash
sudo -u postgres psql
```

```sql
CREATE USER mi_app_user WITH PASSWORD 'una_contraseña_segura';
CREATE DATABASE mi_app_db OWNER mi_app_user;
GRANT ALL PRIVILEGES ON DATABASE mi_app_db TO mi_app_user;
\q
```

**3. Verificar conexión:**

```bash
psql -h localhost -U mi_app_user -d mi_app_db
```

**4. Instalar driver Python:**

```bash
pip install psycopg2-binary
```

**5. Cadena de conexión** (`app/core/database.py`):

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

SQLALCHEMY_DATABASE_URL = "postgresql://mi_app_user:una_contraseña_segura@localhost:5432/mi_app_db"

engine = create_engine(SQLALCHEMY_DATABASE_URL)  # sin connect_args, eso era solo para SQLite

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
```

**6. Nunca hardcodear credenciales — usar `.env`:**

```bash
pip install python-dotenv pydantic-settings
echo ".env" >> .gitignore
```

```
# .env
DATABASE_URL=postgresql://mi_app_user:una_contraseña_segura@localhost:5432/mi_app_db
```

```python
# app/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    class Config:
        env_file = ".env"

settings = Settings()
```

```python
# app/core/database.py
from app.core.config import settings
engine = create_engine(settings.database_url)
```

**7. Todo lo demás (`models/`, `schemas/`, `get_db()`, routers) es idéntico a SQLite** — no requiere ningún cambio de código, solo la cadena de conexión y el driver.

**Tipos exclusivos de PostgreSQL (bonus):**

```python
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

class ProductoDB(Base):
    __tablename__ = "productos"
    etiquetas = Column(ARRAY(String))
    metadata_extra = Column(JSONB)
```

**Herramientas visuales opcionales** (solo para inspeccionar datos, no para definir el schema):

```bash
sudo apt install pgadmin4-desktop -y
```
o DBeaver, como alternativa multi-motor.

---

### Relaciones entre tablas (uno-a-muchos)

```python
# categoria.py
from sqlalchemy.orm import relationship

class CategoriaDB(Base):
    __tablename__ = "categorias"
    id = Column(Integer, primary_key=True)
    nombre = Column(String(50))
    productos = relationship("ProductoDB", back_populates="categoria")

# producto.py
from sqlalchemy import ForeignKey

class ProductoDB(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True)
    categoria_id = Column(Integer, ForeignKey("categorias.id"))
    categoria = relationship("CategoriaDB", back_populates="productos")
```

Uso:

```python
producto.categoria.nombre        # navega el JOIN automáticamente
categoria.productos               # lista de productos de esa categoría
```

**Evitar N+1 queries** con carga explícita:

```python
from sqlalchemy.orm import joinedload
categorias = db.query(CategoriaDB).options(joinedload(CategoriaDB.productos)).all()
```

### Migraciones con Alembic (mención — Nivel 4/producción)

`Base.metadata.create_all()` solo crea tablas si no existen; no las actualiza. Para cambios de schema controlados y versionados:

```bash
pip install alembic
alembic init alembic
alembic revision --autogenerate -m "descripción del cambio"
alembic upgrade head        # aplicar
alembic downgrade -1        # revertir
```

---

## Niveles de madurez del backend (referencia rápida)

| Nivel | Qué incluye | Para qué sirve |
|---|---|---|
| 1 — Prototipo | Path/query params + Pydantic + routers, datos en memoria | Demos, práctica, pruebas de concepto |
| 2 — Usable de verdad | + Base de datos persistente + manejo de errores | **Punto de partida sólido para un proyecto personal real** |
| 3 — Usuarios reales | + Autenticación (JWT/OAuth2) + CORS + variables de entorno + testing | Beta con usuarios reales |
| 4 — Producción | + Migraciones (Alembic) + logging + rate limiting + deployment (Docker, HTTPS) + monitoreo | Tráfico real, estabilidad y seguridad |

---

## Nota sobre funciones `async`

Con SQLAlchemy en modo síncrono (lo cubierto en esta guía), los endpoints deben ser `def` normal, no `async def` — las queries son bloqueantes. FastAPI las corre en threadpool automáticamente, sin problema de rendimiento para proyectos chicos/medianos. La versión async (`create_async_engine`, `AsyncSession`, `await db.execute(...)`) se recomienda solo cuando el proyecto realmente necesita alta concurrencia.

**Regla de oro:** si no usás `await` adentro de una función, dejala como `def` normal — un `async def` con código bloqueante adentro es peor que un `def` normal, porque bloquea el event loop completo.
