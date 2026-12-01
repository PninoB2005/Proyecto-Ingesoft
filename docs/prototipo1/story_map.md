# Story map

El mapa organiza las actividades del usuario (columnas) y las tareas que
componen cada actividad, con la historia de `historias_usuario.md` que las
cubre.

## Actividad: Acceder a la cuenta

- Registrarse → HU1 (`POST /auth/register`)
- Iniciar sesión → HU2 (`POST /auth/login`)
- Ver mi cuenta → HU3 (`GET /auth/me`)

## Actividad: Registrar movimientos

- Crear una transacción → HU4 (`POST /transactions`)
- Listar y filtrar transacciones → HU5 (`GET /transactions`)
- Editar o eliminar una transacción → HU6 (`PUT`, `DELETE /transactions/{id}`)

## Actividad: Planificar el gasto

- Crear un presupuesto → HU7 (`POST /budgets`)
- Ver el estado de los presupuestos → HU8 (`GET /budgets/{id}`,
  `GET /dashboard/budget-status`)

## Actividad: Analizar las finanzas

- Ver el resumen del período → HU9 (`GET /dashboard/summary`)
- Ver gastos por categoría → HU9 (`GET /dashboard/expenses-by-category`)
- Ver el resumen mensual del año → HU9 (`GET /dashboard/monthly-summary`)

## Actividad: Administrar el sistema (ADMIN)

- Gestionar categorías → HU10 (`POST`, `PUT`, `DELETE /categories/{id}`)
- Administrar usuarios → HU11 (`GET /admin/users`,
  `PATCH /admin/users/{id}/status`)
