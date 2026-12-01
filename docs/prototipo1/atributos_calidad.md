# Atributos de calidad

## Evidencia de verificación (Req 53)

Fecha de ejecución: 2026-11-30.

Entorno: Windows PowerShell, intérprete del entorno virtual
`backend/.venv` (Python 3.15.2, usado como el "3.12 o superior" del plan).

| Verificación | Comando | Resultado |
|--------------|---------|-----------|
| Importación de módulos | `pkgutil.walk_packages` + `importlib.import_module` sobre `app` | 122 módulos importados, 0 fallidos |
| Migración del esquema | `python -m alembic upgrade head` | Aplicó la revisión `0001` sin error |
| Coherencia del esquema | `python -m alembic check` | "No new upgrade operations detected" |
| Inicialización (1.ª vez) | `python -m app.cli.init_data` | "Categorías: 7 creada(s), 0 conservada(s)"; "Administrador inicial creado." |
| Inicialización (2.ª vez) | `python -m app.cli.init_data` | "Categorías: 0 creada(s), 7 conservada(s)"; "Administrador inicial: el correo electrónico ya está registrado." (idempotencia, Req 25.7, 44.5) |
| Suite completa | `pytest` | 3465 aprobadas, 0 fallidas, 0 errores |
| Cobertura | `pytest --cov=app.domain --cov=app.application --cov-report=html --cov-report=term` | 94% de líneas en `app.domain` y `app.application`; informe en `backend/htmlcov/index.html` |
| Marcas prohibidas | búsqueda de `skip`, `skipif`, `xfail`, `pragma: no cover` en `tests/` | 0 coincidencias |

### Verificación del servidor en vivo (Req 53.3)

Ejecutada manualmente por el usuario el 2026-12-01 con
`python -m uvicorn app.main:app --reload`.

| Comprobación | Resultado observado |
|--------------|---------------------|
| Arranque del servidor | "Application startup complete" en `http://127.0.0.1:8000` |
| Swagger UI | `GET /docs` → 200 OK; la página muestra "Budgetly API 1.0.0", las etiquetas y el botón "Authorize" |
| ReDoc | `GET /redoc` → 200 OK |
| Esquema OpenAPI | `GET /openapi.json` → 200 OK |
| Método no soportado | `GET /api/v1/auth/register` (register es POST) → 405 Method Not Allowed |
| Ruta protegida sin token | `GET /api/v1/admin/users/{user_id}` → 401 Unauthorized |
| Raíz sin recurso | `GET /` → 404 Not Found con el formato de error D7 |

### Limitaciones registradas

- La verificación de un entorno virtual temporal nuevo (`pip install` +
  `pip check` en `$env:TEMP`, Req 52.3) no se automatizó en este entorno porque
  la shell interrumpe las operaciones de larga duración. El `pip check` del
  entorno `backend/.venv` ya se ejecutó sin conflictos en la tarea 1.2.

## Seguridad

- **Hash de contraseñas con Argon2id**: `Argon2PasswordHasher` (pwdlib) genera
  una sal aleatoria por llamada; las respuestas y los logs nunca incluyen la
  contraseña ni el hash.
- **Tokens JWT con expiración**: `PyJwtTokenService` firma `sub`, `iat` y `exp`;
  los tokens inválidos, expirados o de usuarios inexistentes se rechazan con
  401 `INVALID_TOKEN`.
- **Autorización por rol**: `require_admin` restringe las operaciones ADMIN
  (categorías de escritura y `/admin/users`).
- **Aislamiento por propietario (D9)**: `get_for_owner` filtra por identificador
  y propietario en una sola consulta, de modo que un recurso ajeno es
  indistinguible de uno inexistente (404).
- **Formato uniforme de error (D7)**: todas las respuestas de error usan
  `code`, `message` y `details`, sin trazas, SQL ni datos sensibles.
- **Configuración validada**: `SECRET_KEY` de al menos 32 caracteres, algoritmo
  permitido y expiración en rango; los mensajes nunca incluyen el valor.

## Mantenibilidad

- **Arquitectura por capas** con dependencias dirigidas al dominio, verificada
  por `tests/unit/test_architecture.py`.
- **Casos de uso** como unidades de orquestación independientes del framework.
- **Repositorios** tras interfaces `Protocol`, con una implementación SQLAlchemy
  y dobles en memoria para pruebas.
- **Conversión centralizada** entidad↔modelo en `mappers.py`.

## Testabilidad

- **Dobles de prueba** (`FakePasswordHasher`, `FixedClock`, repositorios en
  memoria) para probar los casos de uso sin Argon2, JWT ni base de datos.
- **Base de datos de pruebas temporal** en `tmp_path`, nunca la de desarrollo.
- **Propiedades de corrección** verificadas con pruebas parametrizadas de semilla
  fija (24 propiedades).

## Cifras de pruebas y cobertura

Última ejecución (2026-11-30): 3465 pruebas aprobadas, 0 fallidas, 0 errores;
cobertura de líneas del 94% sobre `app.domain` y `app.application`.
