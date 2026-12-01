# Arquitectura

El backend sigue una arquitectura por capas (estilo hexagonal / clean) con las
dependencias dirigidas hacia el dominio.

## Capas

- **Dominio** (`app/domain`): entidades, objetos de valor, servicios de dominio
  e interfaces de repositorio (`Protocol`). Solo usa la biblioteca estándar.
- **Aplicación** (`app/application`): casos de uso, DTO y puertos
  (`PasswordHasher`, `TokenService`, `Clock`, `UnitOfWork`). Depende del dominio.
- **Core** (`app/core`): configuración, seguridad (Argon2, JWT), catálogo de
  errores, manejadores de error y CORS.
- **Infraestructura** (`app/infrastructure`): motor y sesión SQLAlchemy, modelos
  ORM, repositorios, conversores, reloj y unit of work.
- **Presentación** (`app/presentation`): esquemas Pydantic, routers FastAPI y
  dependencias de inyección.

## Dependencias permitidas (Req 39)

- El dominio no importa ninguna otra capa ni framework.
- La aplicación importa solo el dominio.
- Core, infraestructura y presentación pueden importar dominio y aplicación.
- La presentación compone todo mediante inyección de dependencias de FastAPI.

La prueba `tests/unit/test_architecture.py` recorre con `ast` los módulos de
`app/domain` y `app/application` y falla si importan `fastapi`, `starlette`,
`sqlalchemy`, `pydantic`, `pydantic_settings`, `jwt`, `pwdlib`, `app.core`,
`app.infrastructure` o `app.presentation`, si el dominio importa la aplicación, o
si un módulo no estándar ajeno a `app.` se cuela.

## Diagrama de capas

```mermaid
flowchart TD
    P[Presentación: routers, esquemas, dependencias] --> A[Aplicación: casos de uso, puertos, DTO]
    C[Core: config, seguridad, errores] --> A
    I[Infraestructura: ORM, repositorios, UoW] --> A
    P --> C
    P --> I
    A --> D[Dominio: entidades, VO, servicios, interfaces]
    C --> D
    I --> D
```

## Flujo de una solicitud

1. FastAPI recibe la solicitud y resuelve las dependencias (sesión,
   autenticación, caso de uso).
2. El router construye el comando desde el esquema validado.
3. El caso de uso orquesta el dominio y los repositorios, y confirma con el
   unit of work.
4. El router convierte el resultado al esquema de respuesta.
5. Cualquier excepción se traduce a una respuesta de error con formato D7.
