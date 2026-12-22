# Admin analytics

[Requirements](../../requirements.md) · [Ideas for dashboards](../../suggestions.md)

- **ANA-01** Restrict analytics to admins across the UI and API. Give admins platform-wide and per-account usage views covering all users.
- **ANA-02** Show who creates and runs which kinds of prompts. Distinguish the prompt owner from the runner and group activity by category.
- **ANA-03** Use execution metadata for admin usage reporting. Execution history, including private inputs and responses, belongs to the runner. Public Explore rankings do not grant analytics access.

## Grafana dashboards

**ANA-04** Deliver all nine dashboards incrementally in Grafana. Apply the same admin-only boundary to dashboard links and underlying data queries.

| Dashboard | Coverage |
| --- | --- |
| Overview | Total and active users, prompts and executions |
| Users | Signups, retention, engagement and individual activity |
| Prompts | Categories, tags, versions, forks and visibility |
| Execution | Providers, models, success rates and latency |
| Financial | Credit balances and consumption, platform spend and token usage |
| Search | Search volume, zero-result searches and click-through rates |
| Discovery | Trending prompts, stars and bookmarks |
| Email | Delivery outcomes, failures and retries |
| AI processing | Embedding duration, categorization failures and indexing delays |

**ANA-05** Let admins select an account in Grafana and inspect account information, an activity timeline, prompt creation history, category preferences, execution statistics, model preferences, credit consumption, search behaviour, failed executions and moderation history. Show metadata only. Viewing moderation history does not grant permission to take moderation actions.

## Events and freshness

- **ANA-06** Capture meaningful individual product events so admins can measure conversion and retention. For example, connect a sign-in, search, result click, bookmark, execution and fork to the same account. Exclude sensitive content from event payloads.
- **ANA-07** Vary freshness by metric. Use [PostgreSQL events and materialized views](architecture.md) for reporting. See [metrics and retention](analytics/metrics.md) for configured defaults.

See the [event catalogue and pipeline](analytics/events.md) and [Grafana deployment requirements](analytics/grafana.md).

## Acceptance checks

- Follow a test account from search through execution. Verify the account timeline shows the actions in order without exposing raw inputs or generated output.
- Verify a non-admin cannot open a direct Grafana link or query its data source.
- Confirm all nine dashboard areas are represented and the account view includes all ten information groups.
- Alice creates a coding prompt. Bob runs it twice. The admin can identify Alice as creator and Bob as runner, with two coding runs. Both users are denied access to admin analytics, including via direct API requests.
