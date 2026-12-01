# Requisitos

Esta lista resume los requisitos implementados en el backend, coherente con
`requirements.md` del spec `budgetly-backend`.

## Requisitos funcionales

### Autenticación y cuentas
- RF1. Registro de usuario con nombre, correo electrónico y contraseña; el rol
  asignado siempre es `USER` y la cuenta queda activa.
- RF2. Inicio de sesión que devuelve un token JWT; credenciales incorrectas y
  correo inexistente producen el mismo error, sin revelar cuál falló.
- RF3. Consulta de la cuenta autenticada (`/auth/me`).
- RF4. Un usuario desactivado no puede iniciar sesión ni usar un token previo.

### Transacciones
- RF5. Crear, listar, consultar, modificar y eliminar transacciones propias.
- RF6. El tipo de la transacción debe coincidir con el de su categoría.
- RF7. El monto debe ser positivo, con 2 decimales y dentro de la cota.
- RF8. La fecha debe estar entre 2000-01-01 y 2100-12-31 (se admiten futuras).
- RF9. Filtros por tipo, categoría y rango de fechas; orden por fecha e
  identificador descendentes.

### Presupuestos
- RF10. Crear, listar, consultar, modificar y eliminar presupuestos propios.
- RF11. Un presupuesto es por categoría de gasto y período (mes y año), único
  por propietario.
- RF12. Cada presupuesto reporta su gasto acumulado, porcentaje consumido y
  estado (`OK`, `WARNING`, `EXCEEDED`).

### Categorías
- RF13. Lectura del catálogo para cualquier usuario autenticado.
- RF14. Creación, modificación y eliminación solo por ADMIN.
- RF15. Nombre único por nombre normalizado; una categoría en uso no se elimina
  ni cambia de tipo.

### Dashboard
- RF16. Resumen del período (ingresos, gastos, balance).
- RF17. Gastos por categoría con porcentaje.
- RF18. Resumen mensual del año (12 meses).
- RF19. Estado de los presupuestos del período.

### Administración
- RF20. Listar y consultar usuarios (solo datos de cuenta).
- RF21. Activar o desactivar un usuario; un administrador no puede
  desactivarse a sí mismo.

## Requisitos no funcionales

- RNF1. Contraseñas con Argon2id y sal aleatoria.
- RNF2. Tokens JWT con expiración configurable.
- RNF3. Respuestas de error con formato uniforme (`code`, `message`, `details`).
- RNF4. Aislamiento de datos por propietario.
- RNF5. Montos en aritmética decimal exacta, nunca en punto flotante.
- RNF6. Configuración validada al arranque.
- RNF7. Cobertura de pruebas de al menos 70% en dominio y aplicación.
- RNF8. Arquitectura por capas con dependencias dirigidas al dominio.
