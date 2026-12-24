# Accounts and visibility

[Project status](../../status.md) · [Requirements and acceptance check](../requirements/access.md)

**4 of 4 access requirements verified.** The application uses one configured Keycloak realm. Admins have the same access to other users’ prompts as regular users.

- [x] **ACC-01** The [realm](../../infrastructure/keycloak/prompt-manager-realm.json) supports login and self-registration. [Next.js](../../services/frontend/app/auth/) uses authorization code with PKCE and server-side tokens. [FastAPI](../../services/web/src/app/modules/access/) checks the issuer, subject, audience, client, signature, expiry and realm roles. [Route tests](../../services/web/tests/test_access.py) check anonymous requests across the API and distinguish invalid tokens (401) from insufficient privileges (403).
- [x] **ACC-02** New prompts are private. Only the authenticated owner can revise or restore them. Signed-in users can discover public prompts, run selected versions with local Qwen and create independent private forks. The [editor controls](../../services/frontend/app/prompts/prompt-access.tsx), [library routes](../../services/web/src/app/modules/prompts/library_controller.py) and [ownership tests](../../services/web/tests/test_prompts.py) cover this flow.
- [x] **ACC-03** The [PostgreSQL repository](../../services/web/src/app/modules/prompts/repositories/sql_prompt_repository.py) checks current visibility for reads, history, Explore, featured lists, bookmarks, personal collections and forks. [Search](../../services/web/src/app/modules/prompts/services/prompt_service.py) filters stale hits. [Local execution](../../services/web/src/app/modules/prompts/services/library_service.py) checks access before generation and again before returning output.
- [x] **ACC-04** The [admin API](../../services/web/src/app/modules/access/admin_controller.py) restricts event totals, credit grants and platform model settings to admins. The [featured prompt endpoint](../../services/web/src/app/modules/prompts/library_controller.py) requires the same role. [Direct API tests](../../services/web/tests/test_visibility.py) exercise both roles. [Compose smoke](../../tests/compose_smoke.py) checks Keycloak authorization and [Grafana](analytics/grafana.md) access.

## Revocation acceptance check

The [live test](../../services/web/tests/test_visibility.py) uses a disposable Elasticsearch index and an outer PostgreSQL transaction. Workers cannot see the pending jobs, so only the public version reaches the index. A second user bookmarks, forks and runs the shared prompt. After the owner makes it private, the raw index still matches. The API returns no search result, saved reference or Explore entry, and returns 404 for the original, history and known version run. The reader retains the fork. Additional tests cover revocation during generation, a named collection, featured status and non-owner admins.

See the [run instructions](../../services/web/README.md#access-integration-test). The access checks use local execution. Personal-key providers, credit settlement and private history are tracked under [execution](execution.md) and [funding](credits-and-keys.md).
