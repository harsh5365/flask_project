# Agent coding guide

## Repository layout

- `services/web/` contains the Python 3.14+ FastAPI backend. Organize it as a modular monolith with feature-owned APIs, use cases, repositories, and database configuration.
- `services/frontend/` contains the Next.js App Router UI using strict TypeScript, React, and Node.js 24.
- `compose.yaml` runs both applications with PostgreSQL, Elasticsearch, Keycloak, Grafana, Celery, Redis and Ollama. Only PostgreSQL backs the prompt API. Next.js signs in through Keycloak with OAuth 2.0 Authorization Code and PKCE. FastAPI validates access tokens and enforces realm roles.
- `tests/compose_smoke.py` checks the running stack. Keep it in sync with changes to the prompt API, rendered UI, or service connectivity.

Each application has its own Dockerfile and build context. Add dependencies only when needed. Update `pyproject.toml` and `uv.lock` together in `services/web/`, or `package.json` and `package-lock.json` together in `services/frontend/`.

## Backend

Paths in this section are relative to `services/web/`. Wire dependencies and routers in `src/app/app.py`. The `ai-demo` CLI lives in `src/app/__init__.py`.

### Feature structure

```text
src/app/modules/<feature>/
├── controller.py
├── entities.py
├── schemas.py
├── errors.py
├── services/
│   └── <entity>_service.py
├── repositories/
│   ├── <entity>_repository.py
│   └── <adapter>_<entity>_repository.py
├── configurations/
│   ├── database.py
│   ├── base.py
│   └── alembic.ini
├── database_models.py
└── migrations/
```

- `controller.py` — FastAPI router and HTTP endpoints. Parse request data, call a service, and translate results or errors into HTTP responses. Keep business rules out.
- `entities.py` — storage-independent domain values.
- `schemas.py` — Pydantic request/response schemas for the API.
- `services/<entity>_service.py` — use cases and validation. Depend on repository contracts, not concrete storage or cache implementations.
- `repositories/<entity>_repository.py` — repository protocol used by services.
- `repositories/*_repository.py` — concrete repository adapters such as SQLAlchemy, memory, or cache decorators. Keep HTTP concerns out.
- `configurations/` — module-owned, infrequently changed setup such as database engines, connection settings, and migration tool configuration.
- `database_models.py` and `migrations/` — persistence mappings and schema migrations owned by the feature.
- `errors.py` defines feature exceptions that controllers translate into HTTP responses.

Requests flow from the controller through the service and repository contract to the database adapter. Services return domain entities. Controllers handle HTTP serialization and status codes. Avoid cross-feature imports of implementation details. Expose a small public interface from a feature's `__init__.py` only when another module needs it.

### Caching

Keep caching outside service use cases. When needed, add a repository decorator under `repositories/` that implements the same repository protocol and wraps the existing database repository. It should cache reads and invalidate or refresh affected entries after writes. Select and compose the cache decorator in `app.py`. This keeps controller and service code unchanged. Use a shared cache backend such as Redis if the app runs in multiple processes. Keep TTL and invalidation behavior in the decorator or its cache adapter, not in the service.

### Python conventions

- Define at most one class per Python file. This applies to protocols, domain entities, ORM mappings, and exceptions as well as services and adapters.
- Use type annotations and focused modules. Prefer constructor injection for dependencies.
- Add a repository protocol before adding an implementation so services remain storage-independent.
- Keep route handlers thin and return appropriate HTTP responses.
- Use `create_app(test_config=None)` for application setup. Avoid module-level app instances.
- Do not put secrets in source code. Configure database URLs through environment variables, using the shared `DATABASE_URL`.
- Preserve the `src/app/modules/<feature>` package layout and use absolute imports from `app`.

## Frontend

- Use strict TypeScript for all frontend code. Use `.tsx` for React components with JSX and `.ts` for route handlers, configuration and other modules. Type API responses, component props and Server Action inputs.
- Keep prompt reads and mutations server-side in `services/frontend/app/prompts/`. Use `API_URL` for the FastAPI base URL. It defaults to `http://127.0.0.1:8000` locally and points to `http://web:8000` in Compose.
- Fetch fresh prompt data with `cache: "no-store"` and call `revalidatePath("/prompts")` after successful Server Actions. Keep form validation consistent with the API.
- Use `app/layout.tsx` for the shared layout, `app/styles.css` for styles, and `app/error.tsx` for the route error boundary. Preserve standalone output in `next.config.ts` for the Docker build.

## Run and verify

### Full stack from the repository root

Follow [README.md](README.md) to initialize `POSTGRES_PASSWORD`, `REPORT_PASSWORD`, `GRAFANA_PASSWORD`, `KEYCLOAK_ADMIN_PASSWORD`, `DEMO_USER_PASSWORD` and `DEMO_ADMIN_PASSWORD` in the private root `.env`. The web container applies migrations once PostgreSQL is healthy.

```sh
docker compose up -d --build --wait
docker compose run --rm smoke
```

The smoke test verifies prompt authorization, editor rendering, login, logout, Grafana, Elasticsearch, and Keycloak. Run it with all services up.

### Local development

Run the backend from `services/web/`. Start PostgreSQL with `docker compose up -d --wait postgres` at the root. Export `PGPASSWORD` from the private `POSTGRES_PASSWORD` in `.env`. Use the same `DATABASE_URL` for migrations and the API.

```sh
uv sync
uv run ai-demo db upgrade
uv run ai-demo
```

For schema changes, run `uv run ai-demo db revision -m "describe the change"` and review the generated migration in the owning module’s `migrations/versions/` directory or `src/app/database/migrations/versions/` for shared changes before applying it.

In a second terminal, run `npm ci` and `npm run dev` from `services/frontend/`. Run `npm run typecheck` for TypeScript checks and `npm run build` to check the production build. Open the [prompt workspace](http://127.0.0.1:3000) or [API docs](http://127.0.0.1:8000/docs).
