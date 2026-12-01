# Patrones de diseño

Solo se documentan patrones presentes en el código entregado.

## Repository

Necesidad: desacoplar los casos de uso de la tecnología de persistencia y poder
probarlos sin base de datos.

- Interfaces (`Protocol`) en `app/domain/repositories/`:
  `user_repository.py`, `category_repository.py`, `transaction_repository.py`,
  `budget_repository.py`.
- Implementaciones SQLAlchemy en
  `app/infrastructure/repositories/sqlalchemy_*_repository.py`.
- Dobles en memoria en `tests/memory_repositories.py`.

## Inyección de dependencias

Necesidad: componer los casos de uso con sus repositorios, servicios y adaptadores
sin acoplar la presentación a implementaciones concretas.

- Dependencias de FastAPI en `app/presentation/api/dependencies/`
  (`database.py`, `services.py`, `repositories.py`, `use_cases.py`, `auth.py`).
- `app/main.py` registra los adaptadores en `app.state` y las pruebas los
  sustituyen con `dependency_overrides`.

## Caso de uso (Use Case / Interactor)

Necesidad: encapsular cada operación de negocio como una unidad independiente del
framework.

- Un módulo por operación en `app/application/use_cases/{auth,transactions,
  budgets,categories,dashboard}/`, cada uno con un método `execute`.

## Unit of Work

Necesidad: que un caso de uso confirme todos sus cambios de forma atómica.

- Puerto `UnitOfWork` en `app/application/ports.py`; adaptador
  `SqlAlchemyUnitOfWork` en `app/infrastructure/database/unit_of_work.py`.

## Principios SOLID

- **S (responsabilidad única)**: `Money`
  (`app/domain/value_objects/money.py`) solo representa y opera cantidades
  monetarias; la persistencia la hace `MoneyCents` en infraestructura.
- **O (abierto/cerrado)**: nuevos adaptadores de `PasswordHasher`
  (`app/application/ports.py`) se añaden sin tocar los casos de uso; p. ej.
  `Argon2PasswordHasher` y `FakePasswordHasher`.
- **L (sustitución de Liskov)**: `InMemoryBudgetRepository`
  (`tests/memory_repositories.py`) sustituye a `SqlAlchemyBudgetRepository`
  (`app/infrastructure/repositories/sqlalchemy_budget_repository.py`) cumpliendo
  el mismo `Protocol`.
- **I (segregación de interfaces)**: cada repositorio declara solo los métodos
  que usan sus casos de uso; p. ej. `CategoryRepository`
  (`app/domain/repositories/category_repository.py`) expone `is_referenced`,
  usado por `DeleteCategory`.
- **D (inversión de dependencias)**: `CreateTransaction`
  (`app/application/use_cases/transactions/create_transaction.py`) depende de
  los `Protocol` `TransactionRepository` y `UnitOfWork`, no de SQLAlchemy.
