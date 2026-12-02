# Moni — Frontend

Aplicación web de finanzas personales **Moni**, construida con React + TypeScript +
Vite y conectada al backend FastAPI incluido en este repositorio (`../backend`).

## Tecnologías

- React 18 + TypeScript
- Vite 6
- React Router 6
- Tailwind CSS 3 (modo claro/oscuro con `class`)
- Axios (instancia centralizada con interceptores)
- Recharts (dona y barras)
- React Hook Form + Zod (formularios y validación)
- Lucide React (iconos)

## Requisitos previos

- Node.js 18+ (probado con Node 26).
- El backend en ejecución (ver `../backend/README.md`).

## Instalación

Desde `frontend/`:

```powershell
npm install
```

Si npm advierte que no ejecutó los scripts de instalación de `esbuild`
(`install-scripts`), ejecútalo manualmente una vez:

```powershell
npm rebuild esbuild
```

## Variables de entorno

Copia el ejemplo y ajústalo si tu backend usa otra URL:

```powershell
Copy-Item .env.example .env
```

| Variable       | Descripción                                   | Valor por defecto                  |
| -------------- | --------------------------------------------- | ---------------------------------- |
| `VITE_API_URL` | URL base del backend (incluye `/api/v1`)      | `http://127.0.0.1:8000/api/v1`     |

## Ejecución en desarrollo

```powershell
npm run dev
```

La app queda en `http://localhost:5173`. El backend ya permite ese origen vía
CORS (`CORS_ORIGINS` en `../backend/.env`). Si el puerto 5173 está ocupado, Vite
usará 5174; ese origen también está incluido en el CORS de ejemplo del backend.

## Build de producción

```powershell
npm run build      # tsc -b + vite build -> dist/
npm run preview    # sirve dist/ localmente
```

## Comprobación de tipos

```powershell
npm run typecheck
```

## Estructura

```
src/
  components/      Componentes reutilizables (ui/) y de layout (layout/)
  context/         Estado global: Auth, Theme, Toast, Layout
  config/          Configuración de navegación
  features/        Componentes por dominio (auth, dashboard, transactions, budgets, categories)
  hooks/           Hooks personalizados (categorías, media query, localStorage)
  lib/             Utilidades: formato COP/fechas, errores, tokens, colores de gráficas
  pages/           Páginas enrutadas
  routes/          Guards de rutas (ProtectedRoute / PublicOnlyRoute)
  services/        Clientes de API por módulo sobre una instancia Axios central
  styles/          CSS global y tokens de tema (claro/oscuro)
  types/           Tipos TypeScript que reflejan los contratos del backend
```

## Credenciales de prueba

El backend incluye un administrador inicial (ver `../backend/.env`):

- Correo: `admin@example.com`
- Contraseña: `12345678`

También puedes registrar un usuario nuevo desde la pantalla de registro.
