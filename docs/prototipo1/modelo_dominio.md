# Modelo de dominio

## Glosario de lenguaje ubicuo

| Término | Significado | Clase en `app.domain` |
|---------|-------------|------------------------|
| Usuario | Persona con cuenta y rol | `entities.user.User` |
| Rol | `USER` o `ADMIN` | `value_objects.enums.Role` |
| Correo electrónico | Correo normalizado único | `value_objects.email.Email` |
| Categoría | Clasificación global de movimientos | `entities.category.Category` |
| Nombre de categoría | Nombre con 1 a 50 caracteres | `value_objects.category_name.CategoryName` |
| Tipo de movimiento | `INGRESO` o `GASTO` | `value_objects.enums.MovementType` |
| Transacción | Ingreso o gasto de un usuario | `entities.transaction.Transaction` |
| Monto | Cantidad con 2 decimales | `value_objects.money.Money` |
| Fecha de transacción | Fecha dentro del rango soportado | `value_objects.transaction_date` |
| Presupuesto | Límite mensual por categoría | `entities.budget.Budget` |
| Período | Mes y año | `value_objects.period.Period` |
| Límite | Monto positivo del presupuesto | `value_objects.money.Money` |
| Estado del presupuesto | `OK`, `WARNING`, `EXCEEDED` | `value_objects.enums.BudgetStatus` |
| Balance | Ingresos menos gastos | `services.balance` |
| Gasto acumulado | Suma de gastos del período | `services.budget_evaluation` |

## Bounded contexts

- **Identidad y acceso**: usuarios, roles, autenticación. Entidad `User`; casos
  de uso `RegisterUser`, `LoginUser`, `AuthenticateToken`, `ListUsers`,
  `GetUser`, `ChangeUserStatus`, `CreateInitialAdmin`.
- **Catálogo de categorías**: categorías globales. Entidad `Category`; casos de
  uso `ListCategories`, `GetCategory`, `CreateCategory`, `UpdateCategory`,
  `DeleteCategory`, `SeedInitialCategories`.
- **Finanzas personales**: transacciones, presupuestos y dashboard. Entidades
  `Transaction` y `Budget`; casos de uso de transacciones, presupuestos y
  dashboard.

## Context map

- Identidad y acceso → Finanzas personales: relación **cliente-proveedor**. Las
  finanzas usan el identificador del usuario autenticado como propietario; no
  modifican la identidad.
- Catálogo de categorías → Finanzas personales: relación **conformista**. Las
  transacciones y presupuestos referencian categorías por identificador y se
  adaptan a su tipo y estado; no alteran el catálogo.

## Agregado Presupuesto

- **Raíz**: `Budget`.
- **Objetos de valor**: `Money` (límite), `Period` (mes y año).
- **Invariantes**:
  - El propietario es un entero positivo.
  - El límite es un `Money` mayor que cero.
  - La categoría asociada es de tipo `GASTO`.
  - A lo sumo un presupuesto por propietario, categoría y período
    (`same_slot_as` / unicidad en base de datos).
- La evaluación (gasto acumulado, porcentaje, estado) se calcula fuera del
  agregado, en `BudgetEvaluationService`, sin mutar el presupuesto.

## Diagrama entidad-relación

```mermaid
erDiagram
    USERS ||--o{ TRANSACTIONS : "owner_id (RESTRICT)"
    USERS ||--o{ BUDGETS : "owner_id (RESTRICT)"
    CATEGORIES ||--o{ TRANSACTIONS : "category_id (RESTRICT)"
    CATEGORIES ||--o{ BUDGETS : "category_id (RESTRICT)"
    USERS {
        int id PK
        string email UK
        string name
        string role "USER|ADMIN"
        bool is_active
        datetime created_at
    }
    CATEGORIES {
        int id PK
        string normalized_name UK
        string name
        string type "INGRESO|GASTO"
        string description
        bool is_active
    }
    TRANSACTIONS {
        int id PK
        int owner_id FK
        int category_id FK
        string type
        int amount_cents
        date transaction_date
        string description
        datetime created_at
    }
    BUDGETS {
        int id PK
        int owner_id FK
        int category_id FK
        int limit_cents
        int month
        int year
        datetime created_at
    }
```
