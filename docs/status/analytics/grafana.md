# Grafana provisioning

[Project status](../../../status.md) · [Requirements and acceptance checks](../../../docs/requirements/analytics/grafana.md)

[Compose](../../../compose.yaml) starts Grafana with local administrator credentials. The [smoke test](../../../tests/compose_smoke.py) checks database health only.

- [ ] **GRA-01** Commit nine dashboard definitions and provisioning files under `infrastructure/grafana/`. Start clean Compose volumes and verify automatic dashboard and data source loading.
- [ ] **GRA-02** Configure a dedicated Keycloak OAuth 2.0 client for Grafana OpenID Connect SSO. Require the application admin role without granting Grafana server administration. Disable alternate login paths and test direct dashboard and query denial.
- [ ] **GRA-03** Provision a dedicated PostgreSQL reader with external credentials. Allow approved views including live balances. Verify writes and raw event, execution and credential reads fail.
