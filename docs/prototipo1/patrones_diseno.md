# Patrones de diseño

Este documento describe los patrones de diseño y principios SOLID identificados en la implementación de Budgetly. Se incluyen patrones arquitectónicos utilizados para organizar el backend y dos patrones GoF aplicados mediante abstracciones e implementaciones intercambiables.

## 1. Patrones arquitectónicos y de aplicación

### 1.1 Repository

**Necesidad:** desacoplar los casos de uso de la tecnología de persistencia y permitir probarlos sin depender de una base de datos real.

**Implementación:**
- Interfaces (`Protocol`) en `app/domain/repositories/`: `user_repository.py`, `category_repository.py`, `transaction_repository.py` y `budget_repository.py`.
- Implementaciones SQLAlchemy en `app/infrastructure/repositories/sqlalchemy_*_repository.py`.
- Dobles en memoria en `tests/memory_repositories.py`.

Los casos de uso dependen de las interfaces y no de las implementaciones concretas de SQLAlchemy.

### 1.2 Inyección de dependencias

**Necesidad:** proporcionar a los casos de uso los repositorios, servicios y adaptadores que necesitan, evitando que creen directamente sus dependencias.

**Implementación:**
- `app/presentation/api/dependencies/database.py`
- `app/presentation/api/dependencies/services.py`
- `app/presentation/api/dependencies/repositories.py`
- `app/presentation/api/dependencies/use_cases.py`
- `app/presentation/api/dependencies/auth.py`

`app/main.py` registra las implementaciones concretas en `app.state`. En las pruebas se utilizan `dependency_overrides` para sustituir dependencias.

### 1.3 Caso de uso (Use Case / Interactor)

**Necesidad:** encapsular cada operación de negocio en una unidad independiente del framework y con una responsabilidad definida.

**Implementación:**

Los casos de uso se encuentran en `app/application/use_cases/`, organizados en los módulos `auth`, `transactions`, `budgets`, `categories` y `dashboard`.

Cada caso de uso expone un método `execute(...)`, recibe sus dependencias mediante el constructor y coordina la operación correspondiente.

### 1.4 Unit of Work

**Necesidad:** garantizar que los cambios asociados a una operación se confirmen como una unidad de trabajo, evitando confirmaciones parciales.

**Implementación:**
- Puerto `UnitOfWork` en `app/application/ports.py`.
- Adaptador `SqlAlchemyUnitOfWork` en `app/infrastructure/database/unit_of_work.py`.

El caso de uso depende de la abstracción y utiliza sus operaciones `commit()` y `flush()` sin depender directamente de SQLAlchemy.

## 2. Patrones GoF

### 2.1 Adapter (Adaptador)

**Problema que resuelve:**

La aplicación necesita operaciones de seguridad para almacenar contraseñas y emitir o validar tokens, pero no debería depender directamente de las bibliotecas externas `pwdlib` y `PyJWT`.

**Solución aplicada:**

Se definen interfaces en la capa de aplicación y se implementan adaptadores en `app/core/security.py`, que traducen las operaciones requeridas por el sistema a las operaciones de las bibliotecas externas.

**Participantes:**

- `PasswordHasher`: puerto que define las operaciones `hash()` y `verify()`.
- `Argon2PasswordHasher`: adaptador que implementa el puerto utilizando `pwdlib` y Argon2id.
- `TokenService`: puerto que define `issue()` y `decode()`.
- `PyJwtTokenService`: adaptador que implementa el puerto utilizando PyJWT.

**Archivos involucrados:**
- `app/application/ports.py`
- `app/core/security.py`

**Ejemplo de implementación:**

`Argon2PasswordHasher` recibe una contraseña y utiliza `pwdlib` para generar su hash Argon2id. La aplicación únicamente conoce el contrato `PasswordHasher`, por lo que no necesita importar ni utilizar directamente la biblioteca externa.

De forma equivalente, `PyJwtTokenService` implementa `TokenService` y encapsula la generación y validación de los tokens mediante PyJWT.

**Diagrama de participantes:**

```mermaid
classDiagram
    class PasswordHasher {
        <<Protocol>>
        +hash(password)
        +verify(password, password_hash)
    }

    class Argon2PasswordHasher {
        +hash(password)
        +verify(password, password_hash)
    }

    class TokenService {
        <<Protocol>>
        +issue(user_id)
        +decode(token)
    }

    class PyJwtTokenService {
        +issue(user_id)
        +decode(token)
    }

    PasswordHasher <|.. Argon2PasswordHasher
    TokenService <|.. PyJwtTokenService
```

### 2.2 Strategy (Estrategia)

**Problema que resuelve:**

Los casos de uso necesitan consultar la fecha y hora actual, pero depender directamente del reloj del sistema dificultaría las pruebas de funcionalidades que dependen del tiempo, como los resúmenes mensuales y la evaluación de presupuestos.

**Solución aplicada:**

Se define el protocolo `Clock`, que abstrae la obtención del instante actual y de la fecha actual. Las implementaciones se pueden sustituir sin modificar los casos de uso.

**Participantes:**

- `Clock`: abstracción que define `now()` y `today()`.
- `SystemClock`: implementación de producción que obtiene la fecha y hora real en UTC.
- `FixedClock`: implementación de prueba que proporciona una fecha fija y permite ejecutar escenarios temporales reproducibles.

**Archivos involucrados:**
- `app/application/ports.py`
- `app/infrastructure/clock.py`
- `tests/fakes.py`

**Ejemplo de implementación:**

Los casos de uso reciben una dependencia de tipo `Clock`. En ejecución normal se utiliza `SystemClock`; durante las pruebas se puede sustituir por `FixedClock`, evitando que los resultados dependan de la fecha en la que se ejecuta la suite.

`FixedClock` es un doble de prueba y no una implementación destinada a producción. Su utilización demuestra la posibilidad de sustituir la fuente de tiempo mediante la abstracción definida por la aplicación.

**Diagrama de participantes:**

```mermaid
classDiagram
    class Clock {
        <<Protocol>>
        +now()
        +today()
    }

    class SystemClock {
        +now()
        +today()
    }

    class FixedClock {
        -_today
        +now()
        +today()
    }

    Clock <|.. SystemClock
    Clock <|.. FixedClock
```

## 3. Principios SOLID

### S - Single Responsibility Principle (Responsabilidad única)

Cada clase debe tener una responsabilidad principal.

**Ejemplo:** `Money` (`app/domain/value_objects/money.py`) representa y realiza operaciones sobre cantidades monetarias. La persistencia de los valores monetarios se maneja por separado mediante `MoneyCents` en infraestructura.

### O - Open/Closed Principle (Abierto/cerrado)

El sistema debe permitir extender comportamientos sin modificar innecesariamente el código existente.

**Ejemplo:** el puerto `PasswordHasher` permite utilizar implementaciones diferentes, como `Argon2PasswordHasher` en producción y `FakePasswordHasher` durante las pruebas, sin modificar los casos de uso que dependen de esta abstracción.

### L - Liskov Substitution Principle (Sustitución de Liskov)

Las implementaciones de una abstracción deben poder sustituirse sin alterar el comportamiento esperado por el consumidor.

**Ejemplo:** `InMemoryBudgetRepository` (`tests/memory_repositories.py`) sustituye a `SqlAlchemyBudgetRepository` (`app/infrastructure/repositories/sqlalchemy_budget_repository.py`) respetando el contrato de `BudgetRepository`.

### I - Interface Segregation Principle (Segregación de interfaces)

Los componentes no deben depender de métodos que no necesitan.

**Ejemplo:** `CategoryRepository` (`app/domain/repositories/category_repository.py`) expone operaciones relacionadas con categorías. Entre ellas, `is_referenced`, utilizada por el caso de uso `DeleteCategory` para comprobar si una categoría está siendo utilizada.

### D - Dependency Inversion Principle (Inversión de dependencias)

Los módulos de alto nivel deben depender de abstracciones y no de implementaciones concretas.

**Ejemplo:** `CreateTransaction` (`app/application/use_cases/transactions/create_transaction.py`) depende de los protocolos `TransactionRepository` y `UnitOfWork`, sin importar directamente clases de SQLAlchemy.

## 4. Conclusión

La implementación de Budgetly combina patrones arquitectónicos y de aplicación, como Repository, Inyección de Dependencias, Use Case y Unit of Work, con los patrones Adapter y Strategy.

Estas decisiones permiten separar las reglas de negocio de los detalles de infraestructura, facilitar las pruebas automatizadas y mantener una estructura extensible. Los principios SOLID complementan esta organización al promover responsabilidades claras, abstracciones y bajo acoplamiento entre los componentes.