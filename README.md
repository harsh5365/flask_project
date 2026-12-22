# AI Demo

Run the local stack with Docker Compose from the repository root. The setup below generates missing passwords and preserves existing ones in `.env`.

```sh
(
  umask 077
  touch .env
  for key in POSTGRES_PASSWORD GRAFANA_PASSWORD KEYCLOAK_ADMIN_PASSWORD DEMO_USER_PASSWORD DEMO_ADMIN_PASSWORD; do
    if ! grep -q "^${key}=" .env; then
      printf '\n%s=%s\n' "$key" "$(openssl rand -hex 24)" >> .env
    fi
  done
)
docker compose up -d --build --wait
docker compose ps
docker compose run --rm smoke
```

| Service | Host access | Address on the shared Compose network |
| --- | --- | --- |
| Next.js | [Task list](http://127.0.0.1:3000) | `frontend:3000` |
| FastAPI | [API docs](http://127.0.0.1:8000/docs) | `web:8000` |
| PostgreSQL | Internal only | `postgres:5432` |
| Elasticsearch | Internal only | `elasticsearch:9200` |
| Keycloak | [Admin console](http://127.0.0.1:8080/admin/) | `keycloak:8080` |
| Grafana | [Grafana](http://127.0.0.1:3001) | `grafana:3000` |

Sign in to Grafana as `admin` with `GRAFANA_PASSWORD` from `.env`. Keep the file private. These passwords initialize new volumes. Editing the file alone does not rotate existing credentials.

Keycloak runs in development mode with its own embedded database. Sign in to the admin console as `admin` with `KEYCLOAK_ADMIN_PASSWORD` from `.env`. The [development realm](infrastructure/keycloak/prompt-manager-realm.json) imports on first startup. Keycloak skips existing realms. Apply subsequent changes through the admin console or CLI. For an existing realm without registration, add `user` to the default roles under **Realm settings → User registration** and enable **User registration** under **Realm settings → Login**.

### Sign in to the application

Open [Prompt Manager](http://127.0.0.1:3000/) using the exact host shown so the login cookie matches the callback. Select **Sign up** to create a Keycloak account or **Log in** to use an existing account. New accounts receive the `user` role and can read and add shared tasks. Email verification is disabled for local development. For the demo accounts, read the corresponding generated password from the private root `.env`.

| Local account | Password variable | Shared task permissions |
| --- | --- | --- |
| `demo-user` | `DEMO_USER_PASSWORD` | List and create |
| `demo-admin` | `DEMO_ADMIN_PASSWORD` | List, create and delete |

The application admin role is separate from Keycloak administration. Use **Sign out** and confirm in Keycloak before switching accounts. These accounts and HTTP settings are for local development only.

The `prompt-web` client uses OpenID Connect and OAuth 2.0 Authorization Code with PKCE. Next.js holds tokens in process memory and gives the browser an opaque HTTP-only cookie. Sessions expire after 15 minutes or when the frontend restarts. Keycloak may still have a single sign-on session. Use a shared session store before scaling out. HTTPS application URLs enable Secure cookies.

FastAPI checks signed access tokens against the realm issuer, `prompt-api` audience and `prompt-web` client. `GET /me` returns the issuer, subject and admin flag. API docs remain public. Role changes and Keycloak logout do not invalidate previously issued JWTs before expiry.

The smoke container exercises both accounts without passing their passwords to the application services. Run backend token tests from `services/web` with `uv run python -m unittest discover -s tests`.

Next.js calls FastAPI server-side using `API_URL`. FastAPI runs Alembic migrations after PostgreSQL is ready. The database and user are both named `tasks`. The PostgreSQL volume starts empty. Existing SQLite data stays separate.

Elasticsearch runs as a single node with authentication disabled for local development. Grafana starts without dashboards or data sources. The task API uses PostgreSQL only. Redis is deferred.

## Manage services

```sh
docker compose up -d --build web      # API, Keycloak and PostgreSQL
docker compose up -d --build frontend # UI and its dependencies
docker compose up -d grafana          # Grafana alone
docker compose up -d --wait keycloak # Keycloak alone
docker compose logs -f web
docker compose exec postgres psql -U tasks -d tasks
docker compose exec elasticsearch curl -fsS localhost:9200/_cluster/health
docker compose down
```

Named volumes preserve PostgreSQL, Elasticsearch, Keycloak and Grafana data across `docker compose down`.

## Develop outside Docker

- Start Keycloak with `docker compose up -d --wait keycloak` after initializing the passwords above.
- Follow the [backend guide](services/web/README.md) from `services/web`. Local development defaults to SQLite in that directory.
- From `services/frontend`, run `npm ci` then `npm run dev` with Node.js 24. Run `npm run typecheck` to check the strict TypeScript frontend. The UI defaults to `http://127.0.0.1:8000` for API calls.

Each application directory has its own Dockerfile and dependency lockfile. The other services use upstream images configured in [compose.yaml](compose.yaml).
