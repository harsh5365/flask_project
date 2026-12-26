# PromptHive API

Start PostgreSQL and Keycloak from the repository root as described in the [setup guide](../../README.md). Run these commands from `services/web` with the generated root `.env`.

```sh
export PGPASSWORD="$(sed -n 's/^POSTGRES_PASSWORD=//p' ../../.env)"
export DATABASE_URL=postgresql+psycopg://tasks@127.0.0.1:5432/tasks
uv sync
uv run ai-demo db upgrade
TEST_DATABASE_URL="$DATABASE_URL" uv run python -m unittest discover -s tests
uv run ai-demo
```

The API, workers and Alembic require PostgreSQL and use the same URL. Use Compose for indexing and search. For a standalone API, set `OLLAMA_URL` and `ELASTICSEARCH_URL` to reachable internal endpoints. API docs are at http://127.0.0.1:8000/docs.

## Database changes

```sh
uv run ai-demo db upgrade                 # apply pending changes
uv run ai-demo db revision -m "add prompt metadata"  # draft a migration
uv run ai-demo db current                 # show applied revision
```

Review generated migrations before committing them. Alembic stores each database's applied revision in `alembic_version`. The equivalent raw Alembic commands remain available when needed; the CLI picks up `DATABASE_URL` automatically.

The old `TASKS_DATABASE_URL` environment variable remains a fallback. One Alembic revision chain spans feature-owned directories. Review generated migrations before applying them. Non-default PostgreSQL schemas use explicit SQL migrations.

## API

All routes below require a Keycloak bearer token.

- `POST /prompts` accepts `title` and 1–50 ordered `messages` with `role` (system, user or assistant) and `content`. Combined content including newline separators is limited to 12,000 characters. Legacy `body` becomes one user message. Optional fields are `tags` (up to 20 of 50 characters each), `note` (500 characters) and `public` (default false).
- `GET /prompts/mine` lists the caller’s latest prompts in save order, newest first.
- `GET /prompts/{id}/versions` returns revisions newest first. Current visibility applies to the whole history.
- `POST /prompts/{id}/versions/{version}/restore` lets the owner append a copy of a revision with current visibility.
- `PUT /prompts/{id}` replaces the current draft with a new version. Only the owner can save. Include `public` to keep a prompt published.
- `GET /prompts/{id}` reads the latest authorized version.
- `GET /prompts?q=...` combines keyword and vector results, then checks current access and version in PostgreSQL.
- `GET /prompts/discover` returns prompt cards, matching creators and personal collections, public categories and a `degraded` flag. Use `rank=relevance&q=...` to search public and owned prompts. Text matches remain available when embedding or index requests fail. Use `suggest=true` for fast text-only suggestions. Public rankings are `recent` (default), `trending`, `starred`, `executed` and `featured`. Optional `category` and `creator` filters match exact names.
- The API learns non-email Keycloak handles on create, edit or opening My prompts. Existing creators appear by name after one of those actions. The migration reads existing categories from indexing events. Public run totals start with the migration and store only hourly prompt counts.
- `GET /prompts/explore` lists current public prompts. Use `q` for case-insensitive title or tag matches, including `#tag` (encode the hash as `%23`). Use `include_mine=true` for global search including the caller’s private prompts. The `featured=true` filter always returns only curated public prompts.
- `GET /prompts/collections` lists the caller’s named collections with visible items. `GET /prompts/{id}/library` returns ownership, saved list names, star count, the caller’s star status and their reported version numbers.
- `PUT /prompts/{id}/star` and `DELETE /prompts/{id}/star` set and clear the caller’s star on a public prompt.
- `POST /prompts/{id}/versions/{version}/report` records a private report on a public revision. Supply a nonblank `reason` of up to 1,000 characters. Repeated requests retain the first report for that account and revision.
- `PUT /prompts/{id}/saved` and `DELETE /prompts/{id}/saved` add and remove a personal reference. `GET /prompts/saved` resolves references against current visibility. All three use the bookmarks list by default. Pass `?collection=work` for a personal named collection.
- `POST /prompts/{id}/versions/{version}/fork` copies a public revision into a new private prompt with a source reference in its first change note.
- `POST /prompts/{id}/versions/{version}/run` takes a JSON object mapping variable names to strings, such as `{"language":"French"}`. It runs the selected saved version on local Qwen and returns `output`. The API does not store the response or spend credits.

### Execution

All routes require a signed-in user. The older synchronous local endpoint above remains available for clients that do not want stored history.

- `GET /runs/settings` returns supported models, per-provider last successful check and source in `catalog`, the runner’s available credit balance, eligible platform models, key storage availability and masked personal key identifiers. Use `GET /runs/settings?prompt=<uuid>` to load personal settings for an accessible prompt and `PUT /runs/settings?prompt=<uuid>` to save them. The editor also saves settings on submission. Settings apply across versions of that prompt for this runner. Each run retains its own snapshot.
- `POST /runs` accepts `{"prompt_id":"<uuid>","version":2,"inputs":{"language":"French"},"settings":{"provider":"ollama","model":"qwen3:4b","max_tokens":512,"temperature":0.3}}`. The token limit ranges from 1 to 4096. Omit temperature to use the model default or supply 0 through 1. A successful submission returns HTTP 202 and an `id`.
- `POST /runs/estimate` accepts the same body as submission. It validates and renders the selected version, then estimates USD from input bytes, message overhead and the output limit. With `settings.funding="platform"` it also returns available credits, the proposed reservation and any cap or balance error. For personal models without a configured rate, `usd` is null. This preview never queues a job, reserves funds or calls the provider. Submission checks limits again inside the transaction.
- Run details, history and stream events include `cancel_requested`, `reserved_credits`, `charged_credits` and `refunded_credits`. Settlement values remain null until known. Local and personal-key runs have no platform charge record.
- `GET /runs/{id}/stream` sends snapshots as server-sent events. Disconnecting leaves the job running. Use `POST /runs/{id}/cancel` to stop it. A running provider connection closes at a subsequent checkpoint. A running job remains active until the worker saves the next checkpoint or stale-claim recovery runs. The final checkpoint preserves partial output and reported usage. Usage and cost can be unknown if the provider never sent final counts.
- `GET /runs?prompt=<uuid>&offset=0` returns up to 20 runs, newest first. Omit the prompt filter for all accessible runs. `GET /runs/{id}` returns one run. Both require current prompt access and the original runner's identity, including for admins. `DELETE /runs/{id}` removes a finished run.
- `PUT /runs/keys/{provider}` saves or replaces your personal key from the `X-Provider-Key` header. Use TLS outside local development. The server checks key format and the provider authenticates at execution. `DELETE /runs/keys/{provider}` removes it. Both operations cancel queued personal-key runs for that provider and account. Already claimed jobs may finish.
- Use the same private Fernet key in `EXECUTION_ENCRYPTION_KEY` on the API and the `workers` container. Keep it separate from PostgreSQL and stable across restarts. Changing it makes stored keys unreadable. Only encrypted key material and a four-character suffix are persisted. A queued run holds an encrypted copy until dispatch or cancellation. Redis receives only the run ID. Never send keys to `POST /runs`. No platform-credit fallback is applied.

### Credits

- `GET /credits?offset=0` returns the caller’s available and reserved credits as decimal strings, up to 20 ledger entries and a `more` flag. Grants increase the balance, reservations reduce it and settlements return unused credits. The ledger survives run deletion.
- `GET /admin/credits` reports policy, committed USD, priced models and configured provider names. `PUT /admin/credits` accepts `{"signup":0,"rate":0,"cap":0,"period":"lifetime"}`. Amounts are nonnegative whole numbers. The rate is credits per USD and cap is USD. The alternate period is `monthly` and uses the reservation month in UTC.
- Compose adds the boolean `email_verified` claim to prompt-web access tokens. A verified subject receives one positive signup allocation on the first account, wallet or run settings check after activation. An admin grant is independent of verification.
- Set `PLATFORM_OPENAI_API_KEY` or `PLATFORM_ANTHROPIC_API_KEY` on the API and execution worker. Platform funding requires a positive cap and rate plus an enabled, priced model. The API checks eligibility at reservation and the worker checks it at claim. External providers default to personal keys. There is no fallback between funding sources.

The platform reserves input bytes plus formatting overhead and the maximum output budget. It charges only reported tokens up to the reservation, releases the remainder, and refunds the full amount if no usage arrived. Actual provider costs can differ after an interruption. The charge record survives private history deletion and contains no prompt text, response or credentials.

[Model rates](src/app/modules/execution/settings.py) are estimates in USD per million tokens. See [OpenAI](https://developers.openai.com/api/docs/pricing), [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing), [Google Gemini](https://ai.google.dev/gemini-api/docs/pricing), [OpenRouter](https://openrouter.ai/openai/gpt-4.1-mini), [Qwen](https://www.alibabacloud.com/help/en/model-studio/model-pricing), [DeepSeek](https://api-docs.deepseek.com/quick_start/pricing) and [Z.ai](https://docs.z.ai/guides/overview/pricing). Estimates use uncached text rates, Singapore pricing for Qwen and peak pricing for DeepSeek. Provider routing, discounts and time of day can change the final charge.

The scheduler and the `workers` container relay queued IDs and purge finished runs after `RUN_RETENTION_DAYS` (default 30, minimum 1). Redelivery cannot reclaim a started run. A five-minute stale heartbeat marks it failed. Only connection establishment failures and explicit rate limits can retry, with at most three attempts total.

### Administration

The Keycloak admin role is required for all of these endpoints. An admin has the same prompt visibility as a regular user.

- `GET /admin/users?offset=0&limit=25` returns a total and up to 100 Keycloak users. Use `limit=0` for the total alone. The API returns 503 if the directory is unavailable.
- `GET /admin/logs?limit=50` lists up to 100 recent analytics events with UTC timestamps, types, actor IDs and categories.
- `GET /admin/analytics` returns event counts by type.
- `PUT /admin/featured/{id}?enabled=true` features a public prompt. Making it private clears the flag.
- `PUT /admin/grants/{uuid}?account={subject}&amount=5` adds positive whole credits and records the admin. Reuse the same UUID on retries. Conflicting reuse returns 409. The target is a Keycloak subject from the configured realm.
- `GET /admin/models` and `PUT /admin/models/{model}?enabled=true` read and update platform model eligibility. Local and personal-key runs are independent of this setting.

### Access integration test

From the repository root with Compose running and both models ready, run

```sh
docker compose exec -T -e LIVE_ACCESS_TEST=1 web sh -c 'TEST_DATABASE_URL="$DATABASE_URL" python -' < services/web/tests/test_visibility.py
```

The test keeps writes in a rollback transaction and indexes only the public revision in a disposable Elasticsearch index. This leaves a stale public hit after revocation without pausing other users’ indexing jobs.

## Structure

The [application factory](src/app/app.py) wires the [access](src/app/modules/access/) and [prompts](src/app/modules/prompts/) routers. The API, workers, analytics provisioning and migrations share [PostgreSQL configuration](src/app/database/). Feature migrations stay with their modules. Shared migrations and historical revisions live under `src/app/database/migrations/versions/`.

See [AGENTS.md](../../AGENTS.md) for coding and architecture guidance.
