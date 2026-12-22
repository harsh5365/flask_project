# Application architecture

[Requirements](../../requirements.md) · [Repository conventions](../../AGENTS.md) · [Open decisions](open-decisions.md)

- **ARC-01** Extend the existing Next.js frontend and FastAPI modular monolith. Keep business rules in feature services behind thin controllers. Use repository contracts for persistence. Maintain the local Docker Compose stack.
- **ARC-02** PostgreSQL owns prompt versions, visibility and persistent job state. Commit a version and its outbox event in one transaction. Workers update Elasticsearch asynchronously. Check current visibility before returning results even when the index lags.
- **ARC-03** Use Celery with Redis as the broker. Separate indexing, execution, email, analytics and maintenance queues so delivery retries can run independently.
- **ARC-04** Run Ollama in a container. Use [Qwen3 4B](https://ollama.com/library/qwen3:4b) for summaries and categories and [Qwen3 Embedding 0.6B](https://ollama.com/library/qwen3-embedding:0.6b) for summary and query vectors. These internal operations are independent of personal execution keys and credits.
- **ARC-05** Store product events in the [dedicated analytics schema](analytics/events.md) in PostgreSQL and use materialized views for aggregated reporting. Serve all [analytics dashboards](analytics.md) in Grafana. Keep live values independent of scheduled aggregate refreshes.

## Indexing flow

1. Authorize the edit and commit the prompt version and outbox event.
2. A worker generates the summary and category, then embeds the summary.
3. Index the current version for keyword and vector retrieval. An older job finishing late must not replace a newer version.

## Acceptance check

Roll back a save and verify that no indexing event survives. Save successfully while workers are stopped, then resume processing. Deliver events out of order and confirm the latest authorized version appears in search.
