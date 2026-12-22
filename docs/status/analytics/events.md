# Analytics events

[Project status](../../../status.md) · [Requirements and acceptance checks](../../../docs/requirements/analytics/events.md)

- [ ] **EVT-01** Migrate the PostgreSQL analytics schema for JSONB events, facts, dimensions and materialized views. Test ingestion with sanitized sample events.
- [ ] **EVT-02** Add outbox writes in each producing feature. Relay committed events through Redis to Celery. Deduplicate by stable event ID. Test rollback, delayed processing and duplicate delivery.
- [ ] **EVT-03** Build facts for runs, searches, prompts, credit usage and delivery. Join user, prompt, category, model and date dimensions. Validate activity, execution, category and retention views against fixtures.

Review proposed event fields and exclusions under [OPEN-05](../open-decisions.md) before finalizing producer contracts.
