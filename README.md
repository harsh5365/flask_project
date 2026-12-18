# AI Demo

A small FastAPI application demonstrating a modular task API with service and repository layers.

## Run locally

```sh
uv sync
uv run ai-demo db upgrade
uv run ai-demo
```

Open `http://127.0.0.1:8000/docs` for the interactive API docs. The tasks module stores data in `tasks.db` in the current working directory by default. Set `TASKS_DATABASE_URL` to a SQLAlchemy database URL to connect it to another relational database. For example:

```sh
# SQLite (default; built into Python)
TASKS_DATABASE_URL='sqlite:///./tasks.db' uv run ai-demo

# PostgreSQL (install a driver, for example: uv add 'psycopg[binary]')
TASKS_DATABASE_URL='postgresql+psycopg://user:password@localhost/tasks' uv run ai-demo

# MySQL (install a driver, for example: uv add pymysql)
TASKS_DATABASE_URL='mysql+pymysql://user:password@localhost/tasks' uv run ai-demo
```

SQLAlchemy supports other relational databases through their dialects and DBAPI drivers. Install the driver for the chosen URL scheme; the repository uses SQLAlchemy's portable ORM and query API. Task schema changes are managed by Alembic through the project's CLI:

```sh
uv run ai-demo db upgrade                 # apply pending changes
uv run ai-demo db revision -m "add due date"  # draft a migration
uv run ai-demo db current                 # show applied revision
```

Review generated migrations before committing them. Alembic stores each database's applied revision in `alembic_version`. The equivalent raw Alembic commands remain available when needed; the CLI picks up `TASKS_DATABASE_URL` automatically.

For an existing database created before Alembic was introduced, first back it up, then run `uv run alembic -c src/app/modules/tasks/configurations/alembic.ini stamp head` to record that its existing schema matches the initial migration. New or empty databases should use `uv run alembic -c src/app/modules/tasks/configurations/alembic.ini upgrade head` instead.

## API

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

Requests flow from the controller through the service and repository contract to the SQL repository. Each module owns its database configuration, table mappings, and migrations. FastAPI generates OpenAPI documentation from the API routes. The tasks database backend is selected with `TASKS_DATABASE_URL`. See [AGENTS.md](AGENTS.md) for coding and architecture guidance for future contributors and agents.
