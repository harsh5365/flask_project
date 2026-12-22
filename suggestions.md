# Prompt Manager suggestions

Use [requirements.md](requirements.md) for agreed scope and [open decisions](docs/requirements/open-decisions.md) for unresolved choices. The proposals below are optional.

## Provider alternatives for later

| Candidate | Why consider it | What to test before adding it |
| --- | --- | --- |
| [Google Gemini API](https://ai.google.dev/gemini-api/docs/text-generation) | First choice for a third hosted provider. It would let users compare the same version across three model families. | Replay a fixed set of templates and compare output quality, time to first token and cost per successful run. |
| [Mistral AI Chat API](https://docs.mistral.ai/api/endpoint/chat) | Another hosted option for users who already have Mistral credentials. | Check message ordering, streaming, token reporting and error handling against the same test cases. |
| [Ollama](https://docs.ollama.com/api/chat) | A local development and portfolio demo option for running downloaded models without hosted API credits. | Measure memory use and latency on the demo machine. Keep this separate from hosted BYOK. |

The MVP uses Ollama for internal classification, summaries and embeddings. The future option above concerns user-initiated prompt execution.

## Admin analytics recommendations

Add a date filter and a user table to the [Grafana dashboards](docs/requirements/analytics.md). Selecting a user should show their creation and execution activity by category, prompt ID, version, provider and model. Keep the prompt owner and the person running it as separate fields.

| Admin question | Suggested measure |
| --- | --- |
| What do people create and run? | Count new prompts, saved revisions, forks and runs separately by category. Count a retry of the same job once for usage. |
| Which prompts attract other users? | Show unique runners and repeat runs per version, excluding the owner's own runs. |
| Are searches useful? | Track zero-result searches and the share of searches followed by a result click or run. |
| Where do free credits go? | Separate platform-funded and BYOK runs. Show input and output tokens, credits consumed and estimated platform spend by user and model. |
| Where do runs fail? | Break down failures by provider and error type. Track queue wait, time to first token, total duration and email failures separately. |

**Recommended access boundary.** Enforce admin permissions on the API. Keep API keys, variable values, prompt bodies, raw search queries and generated responses out of analytics. Use a category and opaque prompt ID for private usage. Log admin access to individual usage records.

**Example acceptance check.** Alice creates a coding prompt and saves two edits. Bob runs version 2 twice using his own key. The admin sees one prompt, two revisions, two BYOK runs and one unique runner. Neither Alice nor Bob can open the analytics endpoint.

## Options for unresolved decisions

- **Analytics storage.** Evaluate ClickHouse later only if reporting workloads warrant a separate database. Consider anomaly detection, predictive analytics and AI-generated insights after the MVP.
- **Admin tools.** Consider account suspension, moderation and a separate append-only audit log for sensitive actions.
- **Monitoring.** Consider Prometheus, Loki and OpenTelemetry for operational monitoring. Evaluate Tempo and Alertmanager later.
- **Retention.** Consider 30 days for execution content, 90 days for execution history metadata. See [approved analytics retention](docs/requirements/analytics/metrics.md) for reporting data.
- **Email.** Consider Mailpit for local tests, recipient verification, expiring links, send limits, confirmation before sharing and abuse reporting.
- **Internal AI.** Benchmark summary quality, category consistency and indexing latency on the intended demo machine.

## Later portfolio work

- Defer licensing features. Revisit reuse terms, attribution and licence selection for public prompts and forks. No licence selector in the MVP.
- Consider personalized Explore recommendations after measuring search and discovery usage.
- Compare two prompt versions using identical test inputs, model settings and evaluation criteria.
- Add CI/CD with automated checks for permissions, migrations, the production frontend build and end-to-end execution using a simulated provider.
