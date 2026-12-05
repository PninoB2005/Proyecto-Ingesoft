# Moni — Backend

## Integrantes del grupo

| Integrante | Nombre | Correo | Documento |
|---|---|---|---|
| Integrante 1 | Pablo Andres Niño Barreto | pninob@unal.edu.co | 1052382006 |

---


## 1. Descripción

Moni es una API REST de finanzas personales. Permite a un usuario registrar ingresos y gastos (transacciones), definir presupuestos mensuales por categoría y consultar su estado financiero en un dashboard. Un administrador gestiona el catálogo global de categorías y el estado de las cuentas de usuario.

La autenticación usa tokens JWT. Hay dos roles: `USER` (gestiona sus propias transacciones y presupuestos) y `ADMIN` (además administra categorías y usuarios).

## 2. Arquitectura

El backend sigue una arquitectura por capas con dependencias dirigidas hacia el dominio:

- `app/domain`: entidades, objetos de valor, servicios e interfaces de repositorio. No depende de ningún framework.
- `app/application`: casos de uso, DTO y puertos. Depende solo del dominio.
- `app/core`: configuración, seguridad (Argon2, JWT), manejo de errores y CORS.
- `app/infrastructure`: persistencia SQLAlchemy, modelos ORM, repositorios, reloj y unit of work.
- `app/presentation`: esquemas Pydantic, routers FastAPI y dependencias.

La prueba `tests/unit/test_architecture.py` verifica que el dominio y la aplicación no importen frameworks ni capas externas.

## 3. Tecnologías

- Python 3.11+
- FastAPI
- Uvicorn
- SQLAlchemy 2.0
- SQLite para desarrollo local
- PostgreSQL 17 para ejecución con Docker Compose
- Pydantic v2
- pydantic-settings
- PyJWT
- pwdlib (Argon2id)
- Alembic
- Psycopg 3
- PyYAML (solo para exportar OpenAPI)
- pytest
- httpx
- pytest-cov
- Docker
- Docker Compose

## 4. Requisitos previos

Para ejecutar el proyecto localmente:

- Python 3.11 o superior.
- Windows PowerShell.
- Git.

Para ejecutar el proyecto con contenedores:

- Docker Desktop instalado y en ejecución.
- Docker Compose disponible.

Si PowerShell bloquea la activación del entorno virtual, ejecute en la sesión actual:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## 5. Instalación

Desde `backend/`:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## 6. Variables de entorno

Copie el archivo de ejemplo y edítelo:

```powershell
Copy-Item .env.example .env
```

Variables:

- `DATABASE_URL`: URL de conexión a la base de datos. Para desarrollo local se utiliza SQLite, por ejemplo `sqlite:///./budgetly.db`.
- `SECRET_KEY`: clave de firma del token, de al menos 32 caracteres.
- `ALGORITHM`: `HS256`, `HS384` o `HS512`.
- `ACCESS_TOKEN_EXPIRE_MINUTES`: entero de 1 a 1440.
- `CORS_ORIGINS`: orígenes permitidos, separados por comas.
- `INITIAL_ADMIN_NAME`: nombre del administrador inicial.
- `INITIAL_ADMIN_EMAIL`: correo del administrador inicial.
- `INITIAL_ADMIN_PASSWORD`: contraseña del administrador inicial.

Genere un `SECRET_KEY` aleatorio con:

```powershell
$bytes = New-Object byte[] 32
[System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
[Convert]::ToBase64String($bytes)
```

El archivo `.env` real no se versiona porque está excluido mediante `.gitignore`. No publique contraseñas, claves JWT ni otros secretos.

## 7. Base de datos

En desarrollo local se utiliza SQLite. Los montos se guardan como enteros de centavos y los instantes en UTC. El archivo por defecto es `backend/budgetly.db`, excluido del repositorio.

Para la ejecución mediante Docker Compose se utiliza PostgreSQL 17. Los datos se almacenan en un volumen Docker persistente, lo que permite conservar la información aunque se detengan o eliminen los contenedores.

## 8. Migraciones

Las migraciones se gestionan con Alembic. Para crear o actualizar el esquema desde la carpeta `backend/`:

```powershell
alembic upgrade head
```

En la ejecución con Docker Compose, las migraciones se ejecutan automáticamente antes de iniciar la API.

## 9. Inicialización de categorías y administrador

Carga las categorías iniciales (operación idempotente) y, si están definidas las variables `INITIAL_ADMIN_*`, crea el administrador inicial:

```powershell
python -m app.cli.init_data
```

En la ejecución con Docker Compose, este proceso se ejecuta automáticamente al iniciar el servicio de la API.

## 10. Ejecución local

Con el entorno virtual activado y las variables de entorno configuradas:

```powershell
uvicorn app.main:app --reload
```

## 11. Ejecución con Docker Compose

Moni permite ejecutar el backend y PostgreSQL mediante Docker Compose, sin necesidad de instalar Python ni PostgreSQL directamente en el equipo.

### Configuración

Desde la carpeta `backend/`, asegúrese de tener configurado el archivo `.env`:

```powershell
Copy-Item .env.example .env
```

Edite las variables necesarias para la ejecución con PostgreSQL. Configure la conexión a la base de datos y las credenciales del administrador inicial.

El archivo `.env` contiene información sensible y no debe subirse al repositorio.

### Construcción e inicio de los servicios

Ejecute:

```powershell
docker compose up -d --build
```

Este comando construye la imagen del backend e inicia los servicios:

- **api:** backend de Moni, desarrollado con FastAPI y Uvicorn.
- **db:** base de datos PostgreSQL 17.

La configuración ejecuta las migraciones de Alembic y la inicialización de categorías y administrador antes de iniciar la API.

### Verificar los contenedores

```powershell
docker compose ps
```

### Consultar los registros

Registros del backend:

```powershell
docker compose logs api
```

Registros de PostgreSQL:

```powershell
docker compose logs db
```

### Detener los servicios

```powershell
docker compose down
```

Este comando detiene y elimina los contenedores y la red creada por Docker Compose, pero conserva los datos almacenados en el volumen de PostgreSQL.

Para detener los servicios y eliminar también los volúmenes:

```powershell
docker compose down -v
```

**Advertencia:** este último comando elimina los datos persistidos de PostgreSQL.

## 12. Swagger

Con el servidor en ejecución:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Esquema: http://127.0.0.1:8000/openapi.json

Para exportar el esquema a `docs/openapi.yaml`:

```powershell
python -m app.cli.export_openapi
```

### Obtener un token y autorizar en Swagger

1. Envíe `POST /api/v1/auth/login` con `email` y `password`.
2. Copie el `access_token` de la respuesta.
3. En `/docs`, pulse "Authorize" e introduzca el token (el esquema es Bearer).

## 13. Pruebas unitarias

```powershell
pytest tests/unit
```

## 14. Pruebas de integración

```powershell
pytest tests/integration
```

## 15. Todas las pruebas

```powershell
pytest
```

## 16. Cobertura

```powershell
pytest --cov=app.domain --cov=app.application --cov-report=html --cov-report=term
```

El informe HTML queda en `backend/htmlcov/index.html`.

## Endpoints

| Método | Ruta | Rol |
|--------|------|-----|
| POST | `/api/v1/auth/register` | público |
| POST | `/api/v1/auth/login` | público |
| GET | `/api/v1/auth/me` | autenticado |
| PATCH | `/api/v1/auth/me` | autenticado |
| PATCH | `/api/v1/auth/me/password` | autenticado |
| POST | `/api/v1/transactions` | autenticado |
| GET | `/api/v1/transactions` | autenticado |
| GET | `/api/v1/transactions/{id}` | autenticado |
| PUT | `/api/v1/transactions/{id}` | autenticado |
| DELETE | `/api/v1/transactions/{id}` | autenticado |
| POST | `/api/v1/budgets` | autenticado |
| GET | `/api/v1/budgets` | autenticado |
| GET | `/api/v1/budgets/{id}` | autenticado |
| PUT | `/api/v1/budgets/{id}` | autenticado |
| DELETE | `/api/v1/budgets/{id}` | autenticado |
| GET | `/api/v1/categories` | autenticado |
| GET | `/api/v1/categories/{id}` | autenticado |
| POST | `/api/v1/categories` | ADMIN |
| PUT | `/api/v1/categories/{id}` | ADMIN |
| DELETE | `/api/v1/categories/{id}` | ADMIN |
| GET | `/api/v1/dashboard/summary` | autenticado |
| GET | `/api/v1/dashboard/expenses-by-category` | autenticado |
| GET | `/api/v1/dashboard/monthly-summary` | autenticado |
| GET | `/api/v1/dashboard/budget-status` | autenticado |
| GET | `/api/v1/admin/users` | ADMIN |
| GET | `/api/v1/admin/users/{id}` | ADMIN |
| PATCH | `/api/v1/admin/users/{id}/status` | ADMIN |