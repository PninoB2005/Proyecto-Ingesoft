# Visión del producto

## Problema

Las personas que quieren controlar sus finanzas personales necesitan registrar
sus ingresos y gastos, organizarlos por categorías, fijar límites de gasto
mensuales y ver de un vistazo cómo van respecto a esos límites. Hacerlo con
hojas de cálculo es propenso a errores y no ofrece alertas ni resúmenes.

## Usuarios objetivo

- **Usuario (`USER`)**: persona que gestiona sus propias finanzas: registra
  transacciones, define presupuestos y consulta su dashboard.
- **Administrador (`ADMIN`)**: responsable del catálogo global de categorías y
  del estado de las cuentas de usuario.

## Alcance del backend

El backend expone una API REST que cubre:

- Registro e inicio de sesión con tokens JWT.
- Gestión de transacciones (ingresos y gastos) propias.
- Gestión de presupuestos mensuales por categoría.
- Catálogo global de categorías (lectura para todos; escritura solo ADMIN).
- Dashboard: resumen del período, gastos por categoría, resumen mensual del año
  y estado de los presupuestos.
- Administración de usuarios (listar, consultar y activar/desactivar).

### Fuera de alcance

- Interfaz de usuario (frontend).
- Recuperación de contraseña, verificación de correo o doble factor.
- Monedas múltiples o conversión de divisas.
- Transacciones recurrentes o programadas.
- Adjuntos o comprobantes.
- Reportes exportables (PDF, Excel).
