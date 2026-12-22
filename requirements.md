# Prompt Manager product requirements

Prompt Manager is a SaaS application for individuals to discover, version, share and run reusable AI prompts. The project doubles as a developer portfolio. The first release should demonstrate a working workflow from prompt creation through execution and usage reporting.

These documents describe the target MVP. The [current application](README.md) is a task-list scaffold. A requirement here records a scope decision, not implementation status.

## Document tree

```text
.
├── requirements.md
├── docs/
│   └── requirements/
│       ├── access.md
│       ├── prompts.md
│       ├── discovery.md
│       ├── execution.md
│       ├── credits-and-keys.md
│       ├── delivery.md
│       ├── analytics.md
│       ├── analytics/
│       │   ├── events.md
│       │   ├── metrics.md
│       │   └── grafana.md
│       ├── architecture.md
│       └── open-decisions.md
└── suggestions.md
```

## Confirmed scope

| Concern | Decisions |
| --- | --- |
| [Access](docs/requirements/access.md) | Accounts, roles, ownership and privacy changes |
| [Prompts](docs/requirements/prompts.md) | Templates, collections, history, forks and community actions |
| [Discovery](docs/requirements/discovery.md) | Hybrid search, AI classification and Explore |
| [Execution](docs/requirements/execution.md) | Providers, settings, streaming, jobs, history and recovery |
| [Credits and keys](docs/requirements/credits-and-keys.md) | Funding, spending limits and personal credentials |
| [Delivery](docs/requirements/delivery.md) | Email formats, recipients and retries |
| [Analytics](docs/requirements/analytics.md) | Grafana dashboards, user activity, events and metric freshness |
| [Analytics pipeline](docs/requirements/analytics/events.md) | Event ownership, outbox, queue and warehouse model |
| [Metrics](docs/requirements/analytics/metrics.md) | Analyses, refresh targets and retention |
| [Grafana](docs/requirements/analytics/grafana.md) | Provisioning, Keycloak SSO and database permissions |
| [Architecture](docs/requirements/architecture.md) | Application boundaries, storage, workers and local AI |

## First end-to-end demonstration

1. Alice signs in, creates a two-message prompt with a variable, publishes it and saves a revision.
2. Bob finds it by meaning, compares versions, forks it and runs a selected version with his own input.
3. Bob streams one response, then submits a background run using the other funding source and requests email delivery.
4. Alice makes the original private. Bob loses access to the original immediately and retains his fork.
5. The admin can distinguish Alice's creation activity from Bob's runs. Neither user can view the analytics dashboard.

## Scope boundaries and maintenance

Scheduled prompt execution, branching, merging, payments, subscriptions and licensing controls are outside the MVP. CI/CD is planned for a later milestone.

- Keep each approved decision in its concern file. Reference its stable ID in development issues and tests. Each file includes an example acceptance check.
- Track unresolved choices in [open decisions](docs/requirements/open-decisions.md). Move a resolved choice into its owning file and update affected checks. Record the date and reason when replacing a decision.
- Keep optional ideas in [suggestions.md](suggestions.md). Add new concerns to both the tree and the table above.
