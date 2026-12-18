# AI Demo

A small Flask application demonstrating MVC with repository and service layers.

## Run locally

```sh
uv sync
uv run ai-demo
```

Open the local address printed by Flask. The example task list is stored in memory and resets when the process stops.

## Structure

```text
src/app/
├── app.py                 # Flask app factory and dependency wiring
└── modules/
    └── tasks/             # One self-contained MVC feature module
        ├── controller.py
        ├── model.py
        ├── service.py
        ├── repository.py
        ├── memory_repository.py
        └── templates/tasks/
```

Requests flow from a controller to a service and then a repository. The controller renders the service result through a view. See [AGENTS.md](AGENTS.md) for coding and architecture guidance for future contributors and agents.
