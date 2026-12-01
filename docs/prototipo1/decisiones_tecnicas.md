# Decisiones técnicas

## Decisiones de requisitos (D1 a D10)

- **D1 — Fechas inclusivas y transacciones futuras**: los filtros por fecha y el
  período incluyen ambos extremos y admiten transacciones con fecha futura
  dentro del rango soportado. Motivo: reflejar el mes natural completo.
- **D2 — Aritmética decimal exacta**: todos los montos y sumas usan `Decimal`;
  en base de datos se guardan como enteros de centavos. Motivo: evitar errores
  de punto flotante en dinero.
- **D3 — Operaciones de administración separadas**: los endpoints `/admin/*` y
  la escritura de categorías requieren rol `ADMIN`. Motivo: separar la gestión
  del catálogo y de cuentas del uso cotidiano.
- **D4 — Categorías globales**: el catálogo es compartido por todos los
  usuarios, no por usuario. Motivo: consistencia del catálogo.
- **D5 — (reservada en el spec)**.
- **D6 — Usuario inactivo**: un usuario desactivado recibe 401 `INACTIVE_USER`
  tanto al iniciar sesión con contraseña correcta como al usar un token previo.
  Motivo: cortar el acceso sin borrar datos.
- **D7 — Formato uniforme de error**: `code`, `message`, `details`. Motivo:
  respuestas predecibles para el cliente.
- **D8 — Período por defecto desde el reloj**: si se omiten mes o año en el
  dashboard, se toman de la fecha actual en UTC. Motivo: comodidad del cliente.
- **D9 — Recurso ajeno indistinguible del inexistente**: `get_for_owner` filtra
  por identificador y propietario en una consulta; ambos casos dan 404. Motivo:
  no filtrar la existencia de recursos de otros.
- **D10 — (reservada en el spec)**.

## Decisiones de diseño (DT1 a DT14)

- **DT1 — `MoneyCents`**: tipo de columna que convierte `Money` a enteros de
  centavos y de vuelta.
- **DT2 — Sumas exactas en SQL y en dominio** con enteros y `Decimal`.
- **DT3 — `UTCDateTime`**: guarda instantes en UTC sin zona y los lee con
  `tzinfo=UTC`.
- **DT4 — Reloj**: `SystemClock` en UTC; `PyJwtTokenService` usa el reloj real
  porque PyJWT compara `exp` con la hora del proceso.
- **DT5 — Unit of Work**: los repositorios hacen `flush`; solo el caso de uso
  confirma con `commit`. `get_session` hace `rollback` y `close` al final.
- **DT6 — `HTTPBearer(auto_error=False)`**: permite devolver
  `NOT_AUTHENTICATED` con el formato D7 en lugar del error por defecto.
- **DT7 — Decodificación del cuerpo con `Decimal`**: `AppRoute`/`AppRequest`
  decodifican el JSON con `parse_float=Decimal` para no perder precisión en los
  montos numéricos.
- **DT8 — `CORS_ORIGINS` como cadena** separada por comas, dividida por
  `cors_origin_list`.
- **DT9 — `create_app(settings=None)`**: compone la app y registra adaptadores en
  `app.state`; las pruebas inyectan dobles con `dependency_overrides`.
- **DT10 — Longitud de nombres y descripciones en el dominio**: los esquemas no
  limitan longitud; esas reglas son 400 del dominio.
- **DT11 — CORS en JSON**: `JsonCORSMiddleware` convierte la respuesta 400 de
  una verificación previa rechazada en una respuesta de error JSON.
- **DT12 — Hash ficticio perezoso**: `LoginUser` verifica contra un hash ficticio
  cuando el usuario no existe, para que el tiempo de respuesta no revele la
  existencia del correo; el hash se calcula una sola vez de forma perezosa.
- **DT13 — `is_valid_db_id`**: descarta identificadores fuera de `1..2^63-1`
  antes de consultar, devolviendo 404 o lista vacía en vez de un error 500.
- **DT14 — Sin biblioteca de PBT**: cada propiedad se verifica con pruebas
  parametrizadas de pytest sobre fronteras más casos generados con semilla fija.

## Decisiones tomadas durante la implementación

- **`TransactionFilters` en el dominio**: vive en
  `app/domain/repositories/transaction_repository.py`, no en la capa de
  aplicación, para que el dominio no importe la aplicación (Req 39.2).
- **`UserNameError`**: subclase de `DomainError` para que la utilidad de
  inicialización pueda nombrar `INITIAL_ADMIN_NAME` ante un nombre inválido
  (Req 25.4).
- **PyYAML solo para exportar OpenAPI**: `app/cli/export_openapi.py` usa
  `yaml.safe_dump` con `sort_keys=True` para producir un archivo determinista;
  no se usa en la ruta de ejecución de la API.
- **`MoneyOut` como serializador Pydantic**: emite el monto como cadena con
  exactamente 2 decimales, sin notación científica.
- **`AppRoute` por router**: cada `APIRouter` usa `route_class=AppRoute` para
  decodificar el cuerpo con `Decimal` de forma uniforme.
