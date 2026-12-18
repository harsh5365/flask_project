# Agent coding guide

## Project

This is a Python 3.14+ FastAPI application using a `src/app` package layout. Organize code as a modular monolith: each feature owns its API, use cases, repository contract and adapters, and database configuration.

## Feature structure

```text
src/app/modules/<feature>/
├── controller.py
├── entities.py
├── schemas.py
├── errors.py
├── services/
│   └── <feature>_service.py
├── repositories/
│   ├── <feature>_repository.py
│   └── <adapter>_<feature>_repository.py
├── configurations/
│   ├── database.py
│   └── ...
├── database_models.py
└── migrations/
```

- `controller.py`: FastAPI router and HTTP endpoints. Parse request data, call a service, and translate results or errors into HTTP responses. Keep business rules out.
- `entities.py`: storage-independent domain values.
- `schemas.py`: Pydantic request/response schemas for the API.
- `services/<feature>_service.py`: use cases and validation. Depend on repository contracts, not concrete storage or cache implementations.
- `repositories/<feature>_repository.py`: repository protocol used by services.
- `repositories/*_repository.py`: concrete repository adapters such as SQLAlchemy, memory, or cache decorators. Keep HTTP concerns out.
- `configurations/`: module-owned, infrequently changed setup such as database engines, connection settings, and migration tool configuration.
- `database_models.py` and `migrations/`: persistence mappings and schema migrations owned by the feature.
- `app.py`: application factory and composition root. Wire each feature's dependencies and include its router.

Request flow: controller → service → repository contract → repository adapter → database. Services return domain entities to controllers; controllers handle HTTP serialization and status codes. Avoid cross-feature imports of implementation details. Expose a small public interface from a feature's `__init__.py` only when another module needs it.

## Caching

Keep caching outside service use cases. When needed, add a repository decorator under `repositories/` that implements the same repository protocol and wraps the existing database repository. It should cache reads and invalidate or refresh affected entries after writes. Select and compose the cache decorator in `app.py`; this keeps controller and service code unchanged. Use a shared cache backend such as Redis if the app runs in multiple processes. Keep TTL and invalidation behavior in the decorator or its cache adapter, not in the service.

## Coding conventions

- Define at most one class per Python file. This applies to protocols, domain entities, ORM mappings, and exceptions as well as services and adapters.
- Use type annotations and focused modules; prefer constructor injection for dependencies.
- Add a repository protocol before adding an implementation so services remain storage-independent.
- Keep route handlers thin and return appropriate HTTP responses.
- Use `create_app(test_config=None)` for application setup; avoid module-level app instances.
- Add third-party dependencies only when needed and update `pyproject.toml` and `uv.lock` together.
- Do not put secrets in source code. Configure database URLs through environment variables, with a module-specific name such as `TASKS_DATABASE_URL`.
- Preserve the `src/app/modules/<feature>` package layout and use absolute imports from `app`.

## Running

- Install/sync: `uv sync`
- Apply task database migrations: `uv run alembic -c src/app/modules/tasks/configurations/alembic.ini upgrade head`
- Run: `uv run ai-demo`
