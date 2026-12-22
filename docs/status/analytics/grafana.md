# Grafana provisioning

[Project status](../../../status.md) · [Requirements and acceptance checks](../../../docs/requirements/analytics/grafana.md)

[Compose](../../../compose.yaml) provisions [nine initial dashboards](../../../infrastructure/grafana/dashboards/) and a PostgreSQL data source. The [smoke test](../../../tests/compose_smoke.py) checks Keycloak roles, listing and reporting queries. Clean-volume verification and coverage of future product metrics remain.

- [ ] **GRA-01** Commit nine dashboard definitions and provisioning files under `infrastructure/grafana/`. Start clean Compose volumes and verify automatic dashboard and data source loading.
- [x] **GRA-02** The [Grafana client](../../../infrastructure/keycloak/prompt-manager-realm.json) uses PKCE. Only application admins receive Viewer access. The smoke test verifies denial for a regular user.
- [ ] **GRA-03** Provision a dedicated PostgreSQL reader with external credentials. Allow approved views including live balances. Verify writes and raw event, execution and credential reads fail.
