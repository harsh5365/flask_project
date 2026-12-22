# AI Demo

Run the local stack with Docker Compose from the repository root. The setup below generates missing passwords and preserves existing ones in `.env`.

```sh
(
  umask 077
  touch .env
  for key in POSTGRES_PASSWORD GRAFANA_PASSWORD KEYCLOAK_ADMIN_PASSWORD; do
    if ! grep -q "^${key}=" .env; then
      printf '\n%s=%s\n' "$key" "$(openssl rand -hex 24)" >> .env
    fi
  done
)
docker compose up -d --build --wait
docker compose ps
docker compose exec -T web python - < tests/compose_smoke.py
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

Keycloak runs in development mode with its own embedded database. Sign in to the admin console as `admin` with `KEYCLOAK_ADMIN_PASSWORD` from `.env`. The frontend and API do not use Keycloak for login yet.

Next.js calls FastAPI server-side using `API_URL`. FastAPI runs Alembic migrations after PostgreSQL is ready. The database and user are both named `tasks`. The PostgreSQL volume starts empty. Existing SQLite data stays separate.

Elasticsearch runs as a single node with authentication disabled for local development. Grafana starts without dashboards or data sources. The task API uses PostgreSQL only. Redis is deferred.

## Manage services

```sh
docker compose up -d --build web      # API and PostgreSQL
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

- Follow the [backend guide](services/web/README.md) from `services/web`. Local development defaults to SQLite in that directory.
- From `services/frontend`, run `npm ci` then `npm run dev` with Node.js 24. The UI defaults to `http://127.0.0.1:8000` for API calls.

Each application directory has its own Dockerfile and dependency lockfile. The other services use upstream images configured in [compose.yaml](compose.yaml).
