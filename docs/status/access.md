# Accounts and visibility

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/access.md)

[Compose](../../compose.yaml) starts Keycloak. The [frontend](../../services/frontend/app/page.js) sends unauthenticated requests to the [task API](../../services/web/src/app/app.py).

- [ ] **ACC-01** Protect all product routes, including discovery.
  1. Configure a Keycloak realm, web client, API audience, user and admin roles, callback URLs and test accounts. Keep secrets outside Git.
  2. Implement Next.js sign-in and logout using OpenID Connect over OAuth 2.0 Authorization Code with PKCE. Keep tokens server-side and use a secure HTTP-only session cookie.
  3. Forward the Keycloak bearer access token on server reads and actions. Validate signature, issuer, audience and expiry in FastAPI. Identify accounts by issuer and subject. Enforce Keycloak grants on each protected route.
  4. Update [Compose smoke coverage](../../tests/compose_smoke.py) for authenticated requests. Test login, logout, missing, expired and wrong-audience tokens (401) and insufficient roles (403).
- [ ] **ACC-02** Set ownership from the authenticated account. Default new prompts to private. Test owner edits, signed-in public reads and runs, and denied edits by other users.
- [ ] **ACC-03** Check current database visibility before exposing any prompt metadata, history or run. Test search, Explore, saved references and direct links with a stale index. Preserve independent forks.
- [ ] **ACC-04** Require the Keycloak application admin role for analytics, curation, grants and platform model controls. Test direct API calls and [Grafana access](analytics/grafana.md) with both roles.
