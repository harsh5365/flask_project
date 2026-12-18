# Agent coding guide

## Project

This is a Python 3.14+ Flask application using a `src/app` package layout. Use modular MVC: organize code by business feature, with each feature owning its MVC and persistence layers.

## Architecture

- `modules/<feature>/`: a self-contained business module. Keep its controller, model, service, repository contract, repository implementations, and templates together.
- `modules/<feature>/controller.py`: Flask blueprint and HTTP endpoints. Parse HTTP input, call a service, and choose a response or template. Keep business rules out of controllers.
- `modules/<feature>/model.py`: feature domain entities and value types. Keep them independent of Flask and persistence implementations.
- `modules/<feature>/service.py`: feature use cases and validation. Depend on repository contracts, not concrete storage classes.
- `modules/<feature>/repository.py`: repository protocol. Put concrete adapters beside it (for example, `memory_repository.py` or `sql_repository.py`). Keep Flask and presentation concerns out.
- `modules/<feature>/templates/`: feature Jinja views. Render data supplied by controllers; do not access repositories or implement business rules.
- `app.py`: application factory and composition root. Wire dependencies and register each feature's blueprint here.

Request flow: feature controller → feature service → feature repository; the service returns domain data to the controller, which renders a feature view or redirects. Avoid cross-feature imports of implementation details; expose a small public interface from each module's `__init__.py` when another module needs it.

## Coding conventions

- Use type annotations and focused modules; prefer constructor injection for dependencies.
- Add a repository protocol before adding an implementation so services remain storage-independent.
- Keep route handlers thin and return appropriate HTTP responses.
- Use `create_app(test_config=None)` for application setup; avoid module-level app instances.
- Add third-party dependencies only when needed and update `pyproject.toml` and `uv.lock` together.
- Do not put secrets in source code. The development secret key must be overridden for deployment.
- Preserve the `src/app/modules/<feature>` package layout and use absolute imports from `app`.

## Running

- Install/sync: `uv sync`
- Run: `uv run ai-demo` (or `uv run flask --app app.app:create_app run`)

The starter tasks module stores data in memory; it resets when the process restarts. Replace it through the `TaskRepository` contract and app factory configuration when durable storage is introduced.
