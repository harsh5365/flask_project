# PromptHive

Create, version, share, and run reusable AI prompts with local or hosted models.

Run the local stack with Docker Compose from the repository root. The setup below generates missing passwords and preserves existing ones in `.env`.

```sh
(
  umask 077
  touch .env
  for key in POSTGRES_PASSWORD REPORT_PASSWORD GRAFANA_PASSWORD KEYCLOAK_ADMIN_PASSWORD DEMO_USER_PASSWORD DEMO_ADMIN_PASSWORD; do
    if ! grep -q "^${key}=" .env; then
      printf '\n%s=%s\n' "$key" "$(openssl rand -hex 24)" >> .env
    fi
  done
)
./up.sh
docker compose ps
docker compose run --rm smoke
```

`./up.sh` builds and starts the stack. Once startup succeeds, it removes the completed `directory`, `models` and `reporting` containers. Their setup results remain in named volumes and PostgreSQL. If startup fails, inspect the logs with `docker compose logs directory models reporting`. Running `docker compose up` directly keeps the setup containers.

| Service | Host access | Address on the shared Compose network |
| --- | --- | --- |
| Next.js | [PromptHive](http://127.0.0.1:3000) | `frontend:3000` |
| FastAPI | [API docs](http://127.0.0.1:8000/docs) | `web:8000` |
| PostgreSQL | `127.0.0.1:5432` | `postgres:5432` |
| Elasticsearch | Internal only | `elasticsearch:9200` |
| Keycloak | [Admin console](http://127.0.0.1:8080/admin/) | `keycloak:8080` |
| Grafana | [Grafana](http://127.0.0.1:3001) | `grafana:3000` |

Sign in to Grafana through Keycloak as `demo-admin`. The application admin role grants Viewer access. Basic login is disabled. `GRAFANA_PASSWORD` initializes the local server administrator and `REPORT_PASSWORD` authenticates the read-only PostgreSQL role. Keep the file private. These passwords initialize new volumes. Editing the file alone does not rotate existing credentials.

Keycloak runs in development mode with its own embedded database. Sign in to the admin console as `admin` with `KEYCLOAK_ADMIN_PASSWORD` from `.env`. The [development realm](infrastructure/keycloak/prompt-manager-realm.json) imports on first startup. Keycloak skips existing realms. Apply subsequent changes through the admin console or CLI. For an existing realm missing Grafana, import the `grafana` client object from the realm file through **Clients → Import client** before running smoke checks. For an existing realm without registration, add `user` to the default roles under **Realm settings → User registration** and enable **User registration** under **Realm settings → Login**.

### Sign in to the application

The [PromptHive login theme](infrastructure/themes/prompthive/login) follows PromptHive’s light or dark selection on the same hostname. A preference cookie scoped to `/realms/prompt-manager/` shares the choice across ports. Without it, Keycloak follows system appearance. On startup, `directory` sets this theme for `prompt-web` sign-in and registration, replacing any previous client selection. Run `./up.sh` to apply changes to an existing stack.

Open [PromptHive](http://127.0.0.1:3000/) at this address. Login and signup requests from `localhost:3000` redirect here before Next.js sets the login cookie. Select **Sign up** to create a Keycloak account or **Log in** to use an existing account. New accounts receive the `user` role and can create private prompts. Email verification is disabled for local development. For the demo accounts, read the corresponding generated password from the private root `.env`.

| Local account | Password variable | Platform access |
| --- | --- | --- |
| `demo-user` | `DEMO_USER_PASSWORD` | Prompts |
| `demo-admin` | `DEMO_ADMIN_PASSWORD` | Admin panel and Grafana |

Admins land on the [admin panel](http://127.0.0.1:3000/admin). The sidebar opens the Keycloak user directory, platform model settings, recent application activity and Grafana. The overview counts all realm users, including disabled accounts. Admin sessions visiting the prompt workspace return to the panel. Prompt API permissions are unchanged.

Compose runs `directory` at startup to provision a confidential `prompt-directory` client with the Keycloak `view-users` role and `kc-admin-api` scope. It stores the client secret in a dedicated volume mounted read-only by the API. For a host-run API set `DIRECTORY_SECRET_FILE` to a private file containing that client secret. Without it the directory shows as unavailable.

The application admin role is separate from Keycloak administration. Use **Sign out** and confirm in Keycloak before switching accounts. These accounts and HTTP settings are for local development only.

Signing in opens [My prompts](http://127.0.0.1:3000/prompts). Use the sidebar for My prompts, Bookmarks, [Credits](http://127.0.0.1:3000/prompts?view=credits) and [Run settings](http://127.0.0.1:3000/prompts?view=settings). Manage personal API keys in Run settings. Open a saved prompt to set the provider, model, maximum output tokens and temperature. Select **Save prompt settings** or queue a run to remember your choices for that prompt. Press `/` or use the header search to find prompts, creators and your personal collections. Press Enter to include semantic matches. In Explore, filter public prompts by AI-generated category or browse recently published, trending, most starred, most executed and featured prompts. Trending counts active stars and successful public runs equally over seven days.

- **Create a prompt.** Select **New prompt**, add a system message such as `Translate into {{language}}` and a user message, then enter a language in the preview. Saving keeps the template and discards preview values.
- **Control access.** Prompts start private. Switch to **Public** and save to make every revision available to signed-in users automatically. Making the prompt private again revokes access to its history. Independent forks remain available to their owners.
- **Organize prompts.** Open a saved prompt and select **Collections** to create a private list or toggle membership in existing lists. Open **Bookmarks** to browse them. Each list follows the latest version, and empty lists disappear. A bookmark is independent of these lists.
- **Work with versions.** Choose an earlier version to compare it with the latest, run it locally or restore it as a new version. You can star a public prompt, fork a selected revision into a private copy or report that revision with a reason. Reports are stored privately.

Pastes of at least 1,000 characters or 20 line breaks appear as compact text blocks. Type before or after a block, or choose **Edit** to open it inline. Saving and copying include the full text. The 12,000-character limit covers all messages, including separators. A paste that would exceed it leaves the draft unchanged.

Use the library selector to switch between My prompts, Bookmarks, Explore and Featured. **Run locally** sends a saved revision and its preview values to Qwen through Ollama. The editor streams progress and saves private run history. Choose **Run in background** to leave the page and open **Run history** next to **Run prompt** when you return to watch, cancel or delete a run. Local runs spend no credits. Finished runs expire after 30 days by default. Set `RUN_RETENTION_DAYS` in the private root `.env` to change this.

**Thinking mode** defaults to off for Ollama, Qwen, DeepSeek and Z.ai. Switch it on in Model settings and save the prompt settings or start a run. Model support varies. Thinking can use the output token budget before the final answer starts. Use **Show thinking** in the live result or private run history to inspect any thinking the provider returned. Hiding it keeps the saved text intact. Older Ollama results with only a closing marker display the text that was saved before that marker.

OpenAI, Anthropic, Google Gemini, OpenRouter, Qwen, DeepSeek and Z.ai are opt-in. To enable them, generate a Fernet key with `uv run python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'` from `services/web`. Store it privately as `EXECUTION_ENCRYPTION_KEY` in the root `.env` and recreate the API and `workers`. In **Run settings**, save your personal key for each desired provider. Replacing or removing a key cancels queued runs for that provider. For Gemini use a [Google AI Studio key](https://aistudio.google.com/apikey). For Qwen use an Alibaba Cloud Model Studio Singapore key. Local Ollama requires no key. Your provider bills that key directly. See [execution](services/web/README.md#execution) for credential handling and recovery.

The maintenance worker refreshes the model list on startup and daily at 02:00 UTC. Ollama reports installed models and OpenRouter publishes a public list. For authenticated discovery, set any of `CATALOG_OPENAI_API_KEY`, `CATALOG_ANTHROPIC_API_KEY`, `CATALOG_GEMINI_API_KEY`, `CATALOG_QWEN_API_KEY`, `CATALOG_DEEPSEEK_API_KEY` and `CATALOG_ZAI_API_KEY` in the private root `.env` and recreate `workers`. Providers without a catalog key use [Models.dev](https://models.dev/). The job never uses personal keys. To request an immediate refresh, run `docker compose exec workers celery -A app.worker call maintenance.models`.

Each successful, nonempty listing replaces that provider’s list in PostgreSQL. Failed checks keep the previous list or the built-in defaults. Run settings shows the source and date of the last successful check. Access and supported parameters can vary by account and model. Models without a configured price support personal keys and show an unavailable estimate.

### Platform credits

The [wallet](http://127.0.0.1:3000/prompts?view=credits) shows your available balance, active reservations and credit history. A platform run reserves credits before it queues. Settlement returns unused credits once, including after cancellation. Personal keys and local models bypass the wallet.

1. In [Admin → Credits](http://127.0.0.1:3000/admin?view=credits), choose a one-time signup grant, credits per USD and a lifetime or UTC calendar-month spending cap in whole USD. All amounts start at zero. Existing verified accounts qualify on their next visit. A zero grant pauses allocations. Local self-registration leaves email unverified by default.
2. To grant credits manually, open [Users](http://127.0.0.1:3000/admin?view=users), select **Grant credits**, review the amount and confirm.
3. For paid dispatch, set `PLATFORM_OPENAI_API_KEY` or `PLATFORM_ANTHROPIC_API_KEY` in the private root `.env` and recreate `web` and `workers`. Enable a priced model in [Models](http://127.0.0.1:3000/admin?view=models). It must also be in the current provider catalog. Neither personal nor catalog keys fund platform runs.
4. In a saved prompt, select an eligible model and **Platform credits**. The editor shows the reservation before you run. A zero rate or cap blocks new platform reservations. Existing reservations keep their original conversion rate.

The spending cap covers estimated reservations and settled usage within the application. Actual provider invoices can differ. Configure provider-side limits separately.

After seeding sample prompts, verify a local run with `docker compose run --rm smoke python /tests/execution_smoke.py`. The check runs a private sample with demo-user's local settings and deletes its run record. The [API guide](services/web/README.md#administration) covers admin controls and access tests.

The `prompt-web` client uses OpenID Connect and OAuth 2.0 Authorization Code with PKCE. Next.js gives the browser an opaque HTTP-only cookie. The `redis` container runs a persistent Celery broker on port 6379 and a memory-only Redis process accessible through a Unix socket shared only with the frontend. The latter holds single-use login state for five minutes and sessions for up to eight hours. Next.js refreshes the 15-minute access token on demand during its last minute. Keycloak idle and maximum session limits can require earlier sign-in. Sessions survive frontend restarts. Restarting the `redis` container clears all sessions and briefly interrupts the broker. Queued jobs persist in `redis_data`. HTTPS application URLs enable Secure cookies.

FastAPI checks signed access tokens against the realm issuer, `prompt-api` audience and `prompt-web` client. `GET /me` returns the issuer, subject and admin flag. API docs remain public. Role changes and Keycloak logout do not invalidate previously issued JWTs before expiry.

On a development stack, run `python3 tests/session_smoke.py` from the repository root to verify session survival, concurrent token renewal, the fixed expiry and invalid refresh token handling. This test restarts the frontend and modifies only its own demo session.

The smoke container exercises both accounts without passing their passwords to the application services. Run backend token tests from `services/web` with `uv run python -m unittest discover -s tests`.

Next.js calls FastAPI server-side using `API_URL`. FastAPI runs Alembic migrations after PostgreSQL is ready. The database and user are both named `tasks`. Prompts, the outbox and reporting share PostgreSQL. The database and login retain their original names for existing volumes. Retired task records are preserved in `task_archive.tasks` and have no API routes. The database port is bound to loopback for local development.

Elasticsearch runs as a single node with authentication disabled for local development. Redis brokers five Celery queues. The first start downloads Ollama and both Qwen models into a named volume. Track progress with `docker compose logs -f models`. One `scheduler` container publishes periodic tasks. The `workers` container starts three Celery workers after model setup and Elasticsearch readiness. Each handles one task at a time.

- `execution` runs saved prompts.
- `indexing` summarizes and indexes prompts.
- `maintenance` handles the outbox relay, cleanup, analytics and the reserved email queue.

Admins can open [Queues](http://127.0.0.1:3000/admin?view=queues) in the admin panel. The view checks worker replies and Redis queue depths every 15 seconds by default. Choose manual refresh or a 5, 15, 30 or 60 second interval. Pause a queue to stop new deliveries while active work finishes. Resume restores consumption. Pauses reset when workers restart. Pausing maintenance delays dispatch across queues and periodic jobs can accumulate. A missing worker cannot receive commands. Waiting counts broker messages, excluding work still in PostgreSQL. Success and failure counters track Celery attempts since monitoring began or Redis was cleared. A task may handle a provider error successfully, so check run history for individual model outcomes.

Flower runs inside the Grafana container. The admin page reads the latest 200 jobs through a private Unix socket and lets you filter by state, task, worker or ID. Hide scheduled tasks, sort by runtime or expand an attempt ID for timestamps and Celery retries. The last-minute metrics use this sample. Flower keeps up to 2,000 events in memory and loses history when Grafana restarts. No Flower port is published. The frontend only displays job metadata.

The latest 50 failures show exception types without task inputs or exception messages. Admins can retry the latest failed indexing or analytics outbox attempt once within 24 hours. Automatic outbox recovery continues. Replaying a finished outbox record has no effect. Provider runs cannot be manually replayed here because a provider may already have billed the request.

Each worker has its own capacity. A long task can delay other tasks on the same worker.

### Sample prompts

With the stack running, add 25 private templates to `demo-user` from the repository root.

```sh
docker compose run --rm smoke python /tests/seed_prompts.py
```

Sign in as `demo-user` and open [My prompts](http://127.0.0.1:3000/prompts). Each template has a `sample` tag, a category and preview variables. The seeder skips exact title matches in that account. Renaming a sample makes its original title available again.

The [templates](tests/seed_prompts.py) are original examples inspired by the common uses described in [OpenAI’s ChatGPT usage study](https://openai.com/index/how-people-are-using-chatgpt/).

### Architecture checks

The [backend guide](services/web/README.md) covers versioned prompt endpoints and PostgreSQL tests. Run the following from the repository root with the stack ready.

```sh
docker compose run --rm smoke
docker compose exec -T web python - < tests/index_smoke.py
docker compose exec workers celery -A app.worker inspect active_queues
```

The index check creates and removes a unique test index. Run `docker compose exec -T web python - < tests/queue_smoke.py` to check that execution continues while the test temporarily pauses email consumption. To check recovery, run `docker compose stop workers`, then `docker compose exec -T web python - < tests/worker_smoke.py`. In a second terminal run `docker compose start workers` when prompted.

Grafana provisions nine dashboards against the reporting views. These show event counts as each producer comes online. Credit balances read directly from committed data. Scheduled refreshes update daily activity every 30 seconds by default. Set `REPORT_SECONDS` in `.env` to adjust the interval.

## Server observability

Sign in to Grafana with an application admin account and open [Server Overview](http://127.0.0.1:3001/d/pm-server/server-overview). The dashboard defaults to the last hour and refreshes every 15 seconds. Allow two scrapes for rates and some API traffic for latency percentiles.

- **Active users** counts distinct accounts authenticated by FastAPI over the previous five minutes. Idle browser sessions drop out. Counts reset when the single API process restarts. Multiple replicas would need shared deduplication.
- **API** shows requests per second, authenticated traffic, concurrent requests, busiest route templates, HTTP errors, and p50/p95/p99 response times including streaming. The OpenAPI health probe is excluded. CPU, memory and file descriptors describe the API process only.
- **PostgreSQL** shows connectivity, database size, total and active connections, lock waits, transactions, deadlocks and buffer hits. Each scrape uses a separate short-lived connection to the application database. Its read contributes to transaction statistics.
- **Availability** shows whether Prometheus can scrape the API and Keycloak exporters. The Compose smoke test also checks end-to-end login, API access and dashboard queries.

Prometheus scrapes the internal API listener (`web:9101`), Keycloak management endpoint and itself. Compose publishes none of these metrics ports to the host. The API listener is off unless `METRICS_PORT` is set. Request labels use route templates and status codes, with no user IDs, raw URLs or prompt contents. The Prometheus volume retains up to 15 days of history with a 2 GB retention target.

## Manage services

```sh
docker compose up -d --build web      # API, Keycloak and PostgreSQL
docker compose up -d --build frontend # UI and its dependencies
docker compose up -d grafana prometheus # Reports and server metrics
docker compose up -d --wait keycloak # Keycloak alone
docker compose logs -f web
docker compose exec postgres psql -U tasks -d tasks
docker compose exec elasticsearch curl -fsS localhost:9200/_cluster/health
docker compose down
```

Named volumes preserve PostgreSQL, Elasticsearch, Keycloak, Redis, Ollama, Prometheus and Grafana data across `docker compose down`.

## Develop outside Docker

- Start PostgreSQL and Keycloak with `docker compose up -d --wait postgres keycloak` after initializing the passwords above.
- Follow the [backend guide](services/web/README.md) from `services/web`. Local development uses the same PostgreSQL volume as Compose.
- For local Next.js development, start a private session store with `docker run --rm -d --name prompt-sessions -p 127.0.0.1:6380:6379 redis:7-alpine redis-server --save "" --appendonly no` or set `SESSION_REDIS_URL` to a dedicated Redis instance. Stop the local container with `docker stop prompt-sessions`.
- From `services/frontend`, run `npm ci` then `npm run dev` with Node.js 24. Run `npm run typecheck` to check the strict TypeScript frontend. The UI defaults to `http://127.0.0.1:8000` for API calls.

Each application directory has its own Dockerfile and dependency lockfile. The other services use upstream images configured in [compose.yaml](compose.yaml).
