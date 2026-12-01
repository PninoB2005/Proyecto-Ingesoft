# Historias de usuario

## HU1 — Registro

Como visitante, quiero registrarme con mi nombre, correo y contraseña para
tener una cuenta en Budgetly.

Endpoint: `POST /api/v1/auth/register`.

- Dado un correo no usado y una contraseña de 8 a 128 caracteres, cuando me
  registro, entonces la respuesta es 201 con mi cuenta y rol `USER`.
- Dado un correo ya registrado, cuando intento registrarme, entonces la
  respuesta es 409 `CONFLICT` y no se crea otra cuenta.
- Dada una contraseña de menos de 8 caracteres, cuando me registro, entonces la
  respuesta es 422 con el campo `body.password`.

## HU2 — Inicio de sesión

Como usuario, quiero iniciar sesión para obtener un token y usar la API.

Endpoint: `POST /api/v1/auth/login`.

- Dadas credenciales correctas, cuando inicio sesión, entonces recibo 200 con un
  `access_token` y `token_type` `bearer`.
- Dadas credenciales incorrectas o un correo inexistente, cuando inicio sesión,
  entonces recibo 401 `INVALID_CREDENTIALS` con el mismo mensaje en ambos casos.

## HU3 — Consultar mi cuenta

Como usuario autenticado, quiero ver mis datos de cuenta para confirmar mi
sesión.

Endpoint: `GET /api/v1/auth/me`.

- Dado un token válido, cuando consulto mi cuenta, entonces recibo 200 con mi
  nombre, correo y rol, sin el hash de la contraseña.
- Dado que no envío token, cuando consulto mi cuenta, entonces recibo 401
  `NOT_AUTHENTICATED` con el encabezado `WWW-Authenticate: Bearer`.

## HU4 — Registrar una transacción

Como usuario, quiero registrar un ingreso o gasto para llevar mis finanzas.

Endpoint: `POST /api/v1/transactions`.

- Dada una categoría activa del mismo tipo y un monto positivo, cuando creo la
  transacción, entonces recibo 201 con el monto devuelto como cadena de 2
  decimales.
- Dado un monto de 0 o con 3 decimales, cuando creo la transacción, entonces
  recibo 422.
- Dada una categoría de otro tipo, cuando creo la transacción, entonces recibo
  400 `BUSINESS_RULE_VIOLATION`.

## HU5 — Listar y filtrar transacciones

Como usuario, quiero listar mis transacciones con filtros para analizarlas.

Endpoint: `GET /api/v1/transactions`.

- Dadas varias transacciones, cuando listo, entonces se devuelven ordenadas por
  fecha e identificador descendentes.
- Dado `start_date` posterior a `end_date`, cuando listo, entonces recibo 400.

## HU6 — Editar y eliminar una transacción

Como usuario, quiero modificar o eliminar mis transacciones para corregir
errores.

Endpoints: `PUT /api/v1/transactions/{id}`, `DELETE /api/v1/transactions/{id}`.

- Dada una transacción propia, cuando la modifico, entonces recibo 200 con los
  nuevos valores.
- Dada una transacción de otro usuario, cuando intento consultarla o
  eliminarla, entonces recibo 404.

## HU7 — Crear un presupuesto

Como usuario, quiero definir un presupuesto mensual por categoría para limitar
mi gasto.

Endpoint: `POST /api/v1/budgets`.

- Dada una categoría de gasto y un período sin presupuesto, cuando lo creo,
  entonces recibo 201 con `spent` `0.00`, `percentage` `0.00` y `status` `OK`.
- Dado un presupuesto existente para la misma categoría y período, cuando creo
  otro, entonces recibo 409 `CONFLICT`.
- Dada una categoría de ingreso, cuando creo el presupuesto, entonces recibo
  400.

## HU8 — Ver el estado de mis presupuestos

Como usuario, quiero ver cuánto he gastado respecto a cada presupuesto para
saber si me estoy pasando.

Endpoints: `GET /api/v1/budgets/{id}`, `GET /api/v1/dashboard/budget-status`.

- Dado un gasto del 80% del límite, cuando consulto el presupuesto, entonces el
  estado es `WARNING`.
- Dado un gasto que supera el límite, cuando consulto el presupuesto, entonces
  el estado es `EXCEEDED`.

## HU9 — Consultar el dashboard

Como usuario, quiero ver un resumen de mi período para entender mis finanzas.

Endpoints: `GET /api/v1/dashboard/summary`, `/expenses-by-category`,
`/monthly-summary`.

- Dado un período con transacciones, cuando consulto el resumen, entonces recibo
  ingresos, gastos y balance del mes.
- Dado un período sin transacciones, cuando consulto el resumen, entonces todos
  los totales son `0.00`.

## HU10 — Gestionar categorías (ADMIN)

Como administrador, quiero gestionar el catálogo de categorías para que los
usuarios clasifiquen sus movimientos.

Endpoints: `POST`, `PUT`, `DELETE /api/v1/categories/{id}`.

- Dado un rol ADMIN y un nombre no usado, cuando creo una categoría, entonces
  recibo 201.
- Dado un rol `USER`, cuando intento crear una categoría, entonces recibo 403
  `FORBIDDEN`.
- Dada una categoría en uso, cuando intento eliminarla, entonces recibo 409 con
  un mensaje sin cifras.

## HU11 — Administrar usuarios (ADMIN)

Como administrador, quiero activar o desactivar cuentas para controlar el
acceso.

Endpoints: `GET /api/v1/admin/users`, `PATCH /api/v1/admin/users/{id}/status`.

- Dado un rol ADMIN, cuando desactivo a otro usuario, entonces recibo 200 y ese
  usuario ya no puede iniciar sesión (401 `INACTIVE_USER`).
- Dado que intento desactivarme a mí mismo, cuando envío la petición, entonces
  recibo 400.
