# Analytics pipeline and event catalogue

[Admin analytics](../analytics.md) · [Metrics](metrics.md) · [Grafana](grafana.md)

## Confirmed design

- **EVT-01** Use a dedicated `analytics` schema in the existing PostgreSQL database. Keep raw events with JSONB metadata alongside relational facts, dimensions and materialized reporting views.
- **EVT-02** Feature modules own the actions they record. Save each event to the transactional outbox with its associated change. Relay committed events to a dedicated Celery analytics queue through Redis. The analytics worker owns ingestion and reporting data. Processing the same event twice must produce the same result as processing it once.
- **EVT-03** Model executions, searches, prompt activity, credit usage and email delivery as facts. Dimensions describe users, prompts, categories, models and dates. Materialize recurring analyses such as daily active users, execution statistics, category popularity and retention.

## Proposed event contract for review

Use a stable event ID across retries, event type, schema version, occurrence time, optional actor ID and typed metadata. Preserve the actor separately from the owner. Correlate related events with the IDs below. Exclude credentials, prompt text, variable values, response bodies, recipient addresses and raw search terms.

| Producer | Suggested events | Correlation and measures |
| --- | --- | --- |
| Accounts | account.registered, session.started | User ID, registration time |
| Prompts | prompt.created, prompt.revised, prompt.forked, prompt.visibility_changed | Prompt ID, version, owner, source prompt, category and visibility |
| Community | prompt.starred, prompt.unstarred, prompt.bookmarked, prompt.unbookmarked, prompt.reported | Prompt ID, actor and action |
| Discovery | search.performed, search.result_clicked | Search ID, result count, selected prompt and rank |
| Execution | run.queued, run.started, run.completed, run.failed, run.cancelled | Run ID, prompt version, optional search ID, provider, model, duration, token counts and outcome |
| Credits | credit.granted, credit.reserved, credit.settled, credit.released | Ledger entry, optional run ID, amount and funding source |
| Delivery | email.sent, email.failed | Delivery ID, run ID, attempt and outcome |
| Indexing | indexing.completed, indexing.failed | Version, stage, elapsed time and error category |
| Moderation | moderation.action_recorded | Action ID, affected account and action type pending policy |

## Acceptance checks

- Roll back a prompt creation. No creation event reaches reporting.
- Replay a completed run event twice. The dashboard counts one run and its cost once.
- Delay the worker and verify that committed events are processed after recovery.
