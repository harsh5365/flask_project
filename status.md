# Prompt Manager project status

[Product requirements](requirements.md) · [Local setup](README.md) · Reviewed 2026-12-22

**7 of 42 confirmed requirements implemented (16.7%).** All five architecture checks passed. None of the five [demo steps](requirements.md#first-end-to-end-demonstration) works end to end yet. This count measures requirement coverage, with equal weight per ID. It does not estimate engineering time.

## Document tree

```text
.
├── status.md
└── docs/
    └── status/
        ├── access.md
        ├── prompts.md
        ├── discovery.md
        ├── execution.md
        ├── credits-and-keys.md
        ├── delivery.md
        ├── analytics.md
        ├── analytics/
        │   ├── events.md
        │   ├── metrics.md
        │   └── grafana.md
        ├── architecture.md
        └── open-decisions.md
```

## Implementation inventory

| Area | Complete | Evidence or remaining gap |
| --- | ---: | --- |
| [Architecture](docs/status/architecture.md) | 5/5 | PostgreSQL, worker recovery, queue isolation, local models and reporting verified. |
| [Access](docs/status/access.md) | 1/4 | Keycloak login and role checks protect the scaffold. Ownership applies to reads and edits. Forks and broader product controls remain. |
| [Prompts](docs/status/prompts.md) | 0/4 | Versioned plain-text prompts are available through the API. The editor and history UI remain. |
| [Discovery](docs/status/discovery.md) | 0/3 | Hybrid prompt retrieval works. Tags, collections and Explore remain. |
| [Execution](docs/status/execution.md) | 0/4 | No provider calls or run history. |
| [Credits and keys](docs/status/credits-and-keys.md) | 0/4 | Balance storage exists. Wallet operations and key management remain. |
| [Delivery](docs/status/delivery.md) | 0/2 | No delivery jobs. |
| [Analytics](docs/status/analytics.md) | 0/7 | Prompt activity and indexing events feed initial dashboards. |
| [Events](docs/status/analytics/events.md) | 0/3 | Prompt and indexing ingestion works. Other producers and facts remain. |
| [Metrics](docs/status/analytics/metrics.md) | 0/3 | Daily event counts and live balances work. Metric coverage and retention remain. |
| [Grafana](docs/status/analytics/grafana.md) | 1/3 | Admin SSO verified. Nine initial dashboards use restricted reporting views. |

The [Compose smoke test](tests/compose_smoke.py) passed for login, role enforcement, authenticated task operations, logout and service connectivity. The [token tests](services/web/tests/test_access.py) also passed.

## Suggested build order

1. **Protect the application (complete).** ACC-01 covers the current UI and API. Extend these checks to each new feature.
2. **Save a private prompt.** Implement ownership and a two-message editor with one variable. Use the existing transactional save for structured messages. Verify Alice can reopen both versions and Bob cannot read either. Start capturing events here.
3. **Publish and discover.** Extend indexing and search with tags, comparison and forks. Test privacy changes with indexing paused before adding Explore and community actions.
4. **Run and deliver.** Connect funding, both providers, streaming, queued jobs, history and email. Simulate a timeout and a failed email to check for duplicate costs.
5. **Verify reporting.** Complete dashboard metrics and run the full Alice and Bob demo. Check creator and runner attribution and direct access denial.

## Updating progress

Each checkbox represents one confirmed PRD ID. Check it only when all its tasks and the linked PRD acceptance checks pass. Add implementation and test links, update the counts and review date here, and describe partial work in the relevant file. Track [open decisions](docs/status/open-decisions.md) separately. Exclude proposals and optional suggestions from totals.
