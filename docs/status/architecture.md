# Application architecture

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/architecture.md)

- [x] **ARC-01** The [Next.js page](../../services/frontend/app/page.tsx), [FastAPI factory](../../services/web/src/app/app.py), [prompts module](../../services/web/src/app/modules/prompts/) and [Compose stack](../../compose.yaml) establish the application structure. The [smoke test](../../tests/compose_smoke.py) exercises this scaffold.
- [x] **ARC-02** [Prompt persistence](../../services/web/src/app/modules/prompts/repositories/sql_prompt_repository.py) commits ownership, visibility, a version and outbox jobs together. [PostgreSQL tests](../../services/web/tests/test_architecture.py) cover rollback, duplicate events and stale access. [Worker recovery](../../tests/worker_smoke.py) and [reverse-order indexing](../../tests/index_smoke.py) passed on Compose.
- [x] **ARC-03** [Celery](../../services/web/src/app/worker.py) uses Redis and separate indexing, execution, email, analytics and maintenance workers. The [queue test](../../tests/queue_smoke.py) verified execution continued while email was paused.
- [x] **ARC-04** [Ollama](../../compose.yaml) provisions Qwen3 4B and Qwen3 Embedding 0.6B. The [index check](../../tests/index_smoke.py) exercised local summary generation, classification and summary/query embeddings without provider credentials or credits.
- [x] **ARC-05** [Reporting](../../services/web/src/app/modules/analytics/) ingests committed events and refreshes daily aggregates. [Grafana](../../infrastructure/grafana/) queries those aggregates and a live balance view. The reporting role saw a balance change with the scheduler paused. The [smoke test](../../tests/compose_smoke.py) verifies both views and Keycloak roles.

The execution worker processes saved runs. The email worker awaits a delivery handler. The nine dashboards show initial event counts and live balances. Feature-specific metrics and the remaining event producers are tracked under [analytics](analytics.md).
