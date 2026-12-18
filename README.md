# AI Demo

A small FastAPI application demonstrating a modular task API with service and repository layers.

## Run locally

```sh
uv sync
uv run ai-demo
```

Open `http://127.0.0.1:8000/docs` for the interactive API docs. Tasks are stored in memory and reset when the process stops.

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
        ├── model.py
        ├── service.py
        ├── repository.py
        └── memory_repository.py
```

Requests flow from a controller to a service and then a repository. FastAPI generates OpenAPI documentation from the API routes. See [AGENTS.md](AGENTS.md) for coding and architecture guidance for future contributors and agents.
