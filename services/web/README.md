# Prompt Manager API

Start PostgreSQL and Keycloak from the repository root as described in the [setup guide](../../README.md). Run these commands from `services/web` with the generated root `.env`.

```sh
export PGPASSWORD="$(sed -n 's/^POSTGRES_PASSWORD=//p' ../../.env)"
export TASKS_DATABASE_URL=postgresql+psycopg://tasks@127.0.0.1:5432/tasks
uv sync
uv run ai-demo db upgrade
TEST_DATABASE_URL="$TASKS_DATABASE_URL" uv run python -m unittest discover -s tests
uv run ai-demo
```

The API, workers and Alembic require PostgreSQL and use the same URL. Use Compose for indexing and search. For a standalone API, set `OLLAMA_URL` and `ELASTICSEARCH_URL` to reachable internal endpoints. API docs are at http://127.0.0.1:8000/docs.

## Database changes

```sh
uv run ai-demo db upgrade                 # apply pending changes
uv run ai-demo db revision -m "add due date"  # draft a migration
uv run ai-demo db current                 # show applied revision
```

Review generated migrations before committing them. Alembic stores each database's applied revision in `alembic_version`. The equivalent raw Alembic commands remain available when needed; the CLI picks up `TASKS_DATABASE_URL` automatically.

One Alembic revision chain spans feature-owned directories. Review generated migrations before applying them. Non-default PostgreSQL schemas use explicit SQL migrations.

## API

All routes below require a Keycloak bearer token. Only task deletion requires an administrator.

- `POST /prompts` accepts `title`, `body` and optional `public` (default false).
- `PUT /prompts/{id}` replaces the current draft with a new version. Only the owner can save. Include `public` to keep a prompt published.
- `GET /prompts/{id}` reads the latest authorized version.
- `GET /prompts?q=...` combines keyword and vector results, then checks current access and version in PostgreSQL.

- `GET /tasks` lists tasks.
- `POST /tasks` creates a task with a JSON body such as `{"title": "Write docs"}`.
- `DELETE /tasks/{task_id}` deletes a task.

## Structure

```text
src/app/
├── app.py                 # FastAPI app factory and dependency wiring
└── modules/
    └── tasks/             # Self-contained task feature module
        ├── controller.py
        ├── schemas.py
        ├── entities.py
        ├── errors.py
        ├── database_models.py
        ├── services/
        │   └── task_service.py
        ├── repositories/
        │   ├── task_repository.py
        │   └── sql_task_repository.py
        ├── configurations/
        │   ├── alembic.ini
        │   ├── base.py
        │   └── database.py
        └── migrations/
            ├── env.py
            └── versions/
                └── 0001_create_tasks.py
```

Requests flow from the controller through the service and repository contract to the SQL repository. Each module owns its database configuration, table mappings, and migrations. FastAPI generates OpenAPI documentation from the API routes.  See [AGENTS.md](../../AGENTS.md) for coding and architecture guidance for future contributors and agents.
