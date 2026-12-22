# Accounts and visibility

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/access.md)

The [realm](../../infrastructure/keycloak/prompt-manager-realm.json), [Next.js login](../../services/frontend/app/auth/) and [FastAPI checks](../../services/web/src/app/modules/access/) protect the shared task list. The landing page offers login and self-registration. A temporary new account successfully signed in and received a 403 on admin-only deletion. Both roles can read and create tasks. Only admins can delete. [Token tests](../../services/web/tests/test_access.py) and the [Compose smoke test](../../tests/compose_smoke.py) passed. Grafana uses Keycloak and restricts dashboard access to application admins.

- [x] **ACC-01** Protect all product routes, including discovery.
  1. Configure a Keycloak realm, web client, API audience, user and admin roles, callback URLs and test accounts. Keep secrets outside Git.
  2. Implement Next.js sign-in and logout using OpenID Connect over OAuth 2.0 Authorization Code with PKCE. Keep tokens server-side and use a secure HTTP-only session cookie.
  3. Forward the Keycloak bearer access token on server reads and actions. Validate signature, issuer, audience and expiry in FastAPI. Identify accounts by issuer and subject. Enforce Keycloak grants on each protected route.
  4. Update [Compose smoke coverage](../../tests/compose_smoke.py) for authenticated requests. Test login, logout, missing, expired and wrong-audience tokens (401) and insufficient roles (403).
[Prompt API tests](../../services/web/tests/test_prompts.py) cover owner-only editing and restoration, private defaults and revocation across history, including for a non-owner admin. [Stale search tests](../../services/web/tests/test_architecture.py) cover outdated index hits. Execution, saved references and forks still need coverage.

- [ ] **ACC-02** Set ownership from the authenticated account. Default new prompts to private. Test owner edits, signed-in public reads and runs, and denied edits by other users.
- [ ] **ACC-03** Check current database visibility before exposing any prompt metadata, history or run. Test search, Explore, saved references and direct links with a stale index. Preserve independent forks.
- [ ] **ACC-04** Require the Keycloak application admin role for analytics, curation, grants and platform model controls. Test direct API calls and [Grafana access](analytics/grafana.md) with both roles.
