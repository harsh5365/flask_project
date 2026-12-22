# Prompt Manager project status

[Product requirements](requirements.md) · [Local setup](README.md) · Reviewed 2026-12-22

**10 of 42 confirmed requirements meet their acceptance checks (23.8%).** All five architecture checks passed. Each requirement has equal weight. Partial implementations and developer tools do not increase the count.

**Sharing and revocation are implemented.** In the [demo](requirements.md#first-end-to-end-demonstration), Alice can publish a versioned template. Bob can browse Explore, compare revisions, fork and run a saved version locally. Making the original private revokes access while preserving Bob’s fork. The full walkthrough still needs semantic search in the UI, funded provider runs, delivery and run reporting.

## Available for testing

- **Prompt workspace.** [My prompts](services/frontend/app/prompts/library.tsx) filters by title or tag and switches between personal prompts, bookmarks, Explore and Featured. The [editor](services/frontend/app/prompts/editor.tsx) supports ordered messages, variable previews, change notes, highlighted differences and restore. Saving keeps the template and discards preview values. Restoring creates a new revision.
- **Sample data.** The [seeder](tests/seed_prompts.py) created 25 private templates for `demo-user`. Search for `sample` in the sidebar. Running it again skipped all 25 matching titles. See [setup instructions](README.md#sample-prompts) for seeding either demo account.
- **Appearance.** The [theme switch](services/frontend/app/theme-toggle.tsx) is available on the welcome page and in the workspace. It follows the system theme by default, remembers overrides in browser storage and syncs changes across tabs.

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
| [Access](docs/status/access.md) | 4/4 | Keycloak roles, owner controls, independent forks, local run permissions and immediate revocation verified. Admin checks cover analytics, curation, grants and model settings. |
| [Prompts](docs/status/prompts.md) | 0/4 | Structured editor, variable preview, history, comparison and restore implemented. Local runs, personal references, bookmarks and forks work. Collection workflows, stars, reports and combined acceptance checks remain. |
| [Discovery](docs/status/discovery.md) | 0/3 | [API search](services/web/src/app/modules/prompts/repositories/elastic_index.py) combines keyword and vector matches. User tags are separate from generated categories. The sidebar filters locally. Explore and Featured list public prompts. Creator and collection search, rankings and full acceptance testing remain. |
| [Execution](docs/status/execution.md) | 0/4 | Local Qwen runs selected versions. OpenAI, Anthropic, streaming, queued execution and run history remain open. |
| [Credits and keys](docs/status/credits-and-keys.md) | 0/4 | Admin grants and model eligibility settings persist. Signup allocations, caps, settlement and key management remain. |
| [Delivery](docs/status/delivery.md) | 0/2 | No delivery jobs. |
| [Analytics](docs/status/analytics.md) | 0/7 | Prompt activity and indexing events feed initial dashboards. |
| [Events](docs/status/analytics/events.md) | 0/3 | Prompt and indexing ingestion works. Other producers and facts remain. |
| [Metrics](docs/status/analytics/metrics.md) | 0/3 | Daily event counts and live balances work. Metric coverage and retention remain. |
| [Grafana](docs/status/analytics/grafana.md) | 1/3 | Admin SSO verified. Nine initial dashboards use restricted reporting views. |

## Verification

The frontend passed TypeScript checks and a production build. Chrome checks covered both headers, keyboard operation, system theme changes, reload persistence and a 375 px viewport. The [Compose smoke test](tests/compose_smoke.py) passed for login, role enforcement, the authenticated prompt workspace, theme controls on both pages, logout and service connectivity. The [token tests](services/web/tests/test_access.py) also passed.

The [access tests](services/web/tests/test_visibility.py) verified revocation with a stale Elasticsearch index and a real local model run. They also cover immediate denial during generation, independent fork ownership and admin permissions. Chrome checks covered bookmarks and library navigation.

The [prompt API tests](services/web/tests/test_prompts.py) cover privacy, version access and restore. The [index smoke test](tests/index_smoke.py) checks separate tags, private visibility, out-of-order indexing and paraphrased retrieval. The [discovery acceptance check](docs/requirements/discovery.md#acceptance-check) also requires proving that execution output stays out of search.

## Suggested build order

1. **Verify sharing and revisions in the browser.** Have Alice save a private template, share it and revise it. Confirm Bob can compare versions but cannot edit. Repeat the API revocation scenario through the browser.
2. **Extend discovery.** Expose hybrid search in the UI, add creator and collection search, and complete category browsing and rankings.
3. **Run and deliver.** Connect funding, both providers, streaming, queued jobs, history and email. Simulate a timeout and a failed email to check for duplicate costs.
4. **Verify reporting.** Complete dashboard metrics and run the full Alice and Bob demo. Check creator and runner attribution and direct access denial.

## Updating progress

Each checkbox represents one confirmed PRD ID. Check it only when all its tasks and the linked PRD acceptance checks pass. Add implementation and test links, update the counts and review date here, and describe partial work in the relevant file. Track [open decisions](docs/status/open-decisions.md) separately. Exclude proposals and optional suggestions from totals.
