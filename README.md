# StayWize AI

StayWize AI is a multi-tenant PG and hostel management platform. [`spec.md`](./spec.md) is the product and technical source of truth.

## Current status

Phase 1 authentication and tenancy foundations are in place. Phase 2 now includes organization-scoped property and room inventory, generated beds, tenant onboarding and checkout, monthly rent invoice generation, complaint submission and status updates, and connected role-aware workspaces for managers, owners, and tenants.

## Local development

Copy `.env.example` to `.env` and set `JWT_SECRET` to a random secret. The API reads the repository `.env` and can also read `apps/api/.env`; SQLite is the default for a quick API run. PostgreSQL and Redis services are available through Docker Compose when Docker is installed.

```powershell
cd apps/api
uv sync --extra dev
uv run alembic upgrade head
$env:BOOTSTRAP_OWNER_EMAIL = "owner@example.com"
$env:BOOTSTRAP_OWNER_PASSWORD = "change-this-long-password"
# Optional local accounts for exercising all dashboard roles.
$env:BOOTSTRAP_MANAGER_EMAIL = "manager@example.com"
$env:BOOTSTRAP_MANAGER_PASSWORD = "change-this-long-password"
$env:BOOTSTRAP_TENANT_EMAIL = "tenant@example.com"
$env:BOOTSTRAP_TENANT_PASSWORD = "change-this-long-password"
$env:BOOTSTRAP_ADMIN_EMAIL = "admin@example.com"
$env:BOOTSTRAP_ADMIN_PASSWORD = "change-this-long-password"
uv run python -m app.seed
uv run uvicorn app.main:app --reload
```

```powershell
cd apps/web
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:3000`. The API is served at `http://localhost:8000`; OpenAPI is at `/docs`.
The browser sends API requests through the Next.js rewrite at `/api/v1`, avoiding cross-origin browser requests. The rewrite targets `http://127.0.0.1:8000` by default; set `API_PROXY_TARGET` in `apps/web/.env.local` when the API runs elsewhere, then restart Next.js.

To use the local PostgreSQL service, set `DATABASE_URL=postgresql+asyncpg://staywize:local_only_password@localhost:5432/staywize` in `.env` before migrating. The initial migration enables PostgreSQL row-level security on users in addition to repository scoping.

## API

- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh` (refresh rotation)
- `POST /api/v1/auth/logout`
- `GET /api/v1/auth/me`
- `GET /api/v1/dashboard/me`
- `GET /api/v1/dashboard/owner/summary` (Owner/Admin only)
- `GET /api/v1/property/overview` (organization scoped; tenant responses are limited to the signed-in resident)
- `POST /api/v1/property/properties` (Manager/Owner/Admin)
- `POST /api/v1/property/rooms` (Manager/Owner/Admin; creates beds from sharing count)
- `POST /api/v1/property/tenants` and `POST /api/v1/property/tenants/{id}/checkout` (Manager/Owner/Admin)
- `POST /api/v1/property/invoices/generate` (Manager/Owner/Admin; duplicate tenant/month invoices are prevented)
- `POST /api/v1/property/complaints` and `PATCH /api/v1/property/complaints/{id}`

Apply the Phase 2 schema with `uv run alembic upgrade head`. Tenant portal matching uses the tenant profile email and requires a corresponding tenant login account to be seeded or created through the identity flow.

Errors use `{ "error": { "code", "message", "details" } }`.

## Checks

```powershell
cd apps/api
uv run python -m pytest
uv run ruff check app tests alembic
uv run mypy app
cd ../web
npm.cmd run typecheck
npm.cmd run lint
```
