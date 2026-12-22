# Application architecture

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/architecture.md)

- [x] **ARC-01** The [Next.js page](../../services/frontend/app/page.tsx), [FastAPI factory](../../services/web/src/app/app.py), [task module](../../services/web/src/app/modules/tasks/) and [Compose stack](../../compose.yaml) establish the application structure. The [smoke test](../../tests/compose_smoke.py) exercises this scaffold.
- [ ] **ARC-02** Migrate PostgreSQL for prompts, versions, visibility, jobs and an outbox. Commit versions and events together. Test rollback, worker restart, out-of-order indexing and current access checks.
- [ ] **ARC-03** Add Redis and Celery to Compose. Route indexing, execution, email, analytics and maintenance separately. Verify a blocked email queue leaves execution available.
- [ ] **ARC-04** Provision Ollama with Qwen3 4B and Qwen3 Embedding 0.6B. Test classification and summary/query embeddings without a provider key or wallet debit.
- [ ] **ARC-05** Connect the [analytics schema](analytics/events.md) and materialized views to [Grafana](analytics/grafana.md). Verify live balances while scheduled refreshes are paused.
