# Prompt Manager API

Start PostgreSQL and Keycloak from the repository root as described in the [setup guide](../../README.md). Run these commands from `services/web` with the generated root `.env`.

```sh
export PGPASSWORD="$(sed -n 's/^POSTGRES_PASSWORD=//p' ../../.env)"
export DATABASE_URL=postgresql+psycopg://tasks@127.0.0.1:5432/tasks
uv sync
uv run ai-demo db upgrade
TEST_DATABASE_URL="$DATABASE_URL" uv run python -m unittest discover -s tests
uv run ai-demo
```

The API, workers and Alembic require PostgreSQL and use the same URL. Use Compose for indexing and search. For a standalone API, set `OLLAMA_URL` and `ELASTICSEARCH_URL` to reachable internal endpoints. API docs are at http://127.0.0.1:8000/docs.

## Database changes

```sh
uv run ai-demo db upgrade                 # apply pending changes
uv run ai-demo db revision -m "add prompt metadata"  # draft a migration
uv run ai-demo db current                 # show applied revision
```

Review generated migrations before committing them. Alembic stores each database's applied revision in `alembic_version`. The equivalent raw Alembic commands remain available when needed; the CLI picks up `DATABASE_URL` automatically.

The old `TASKS_DATABASE_URL` environment variable remains a fallback. One Alembic revision chain spans feature-owned directories. Review generated migrations before applying them. Non-default PostgreSQL schemas use explicit SQL migrations.

## API

All routes below require a Keycloak bearer token.

- `POST /prompts` accepts `title` and 1–50 ordered `messages` with `role` (system, user or assistant) and `content`. Combined content including newline separators is limited to 12,000 characters. Legacy `body` becomes one user message. Optional fields are `tags` (up to 20 of 50 characters each), `note` (500 characters) and `public` (default false).
- `GET /prompts/mine` lists the caller’s latest prompts in save order, newest first.
- `GET /prompts/{id}/versions` returns revisions newest first. Current visibility applies to the whole history.
- `POST /prompts/{id}/versions/{version}/restore` lets the owner append a copy of a revision with current visibility.
- `PUT /prompts/{id}` replaces the current draft with a new version. Only the owner can save. Include `public` to keep a prompt published.
- `GET /prompts/{id}` reads the latest authorized version.
- `GET /prompts?q=...` combines keyword and vector results, then checks current access and version in PostgreSQL.

## Structure

The [application factory](src/app/app.py) wires the [access](src/app/modules/access/) and [prompts](src/app/modules/prompts/) routers. The API, workers, analytics provisioning and migrations share [PostgreSQL configuration](src/app/database/). Feature migrations stay with their modules. Shared migrations and historical revisions live under `src/app/database/migrations/versions/`.

See [AGENTS.md](../../AGENTS.md) for coding and architecture guidance.
