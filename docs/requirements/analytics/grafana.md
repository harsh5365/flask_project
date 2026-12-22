# Grafana provisioning and access

[Admin analytics](../analytics.md) · [Metrics](metrics.md)

- **GRA-01** Version-control all nine dashboard definitions and their provisioning configuration. Provision the PostgreSQL data source and dashboards automatically through Docker Compose.
- **GRA-02** Use [Keycloak SSO via OpenID Connect and OAuth 2.0](../access.md) and map the application admin role. Only application admins may access analytics. Dashboard access does not require granting every application admin Grafana server administration privileges.
- **GRA-03** Give Grafana a dedicated read-only PostgreSQL account restricted to approved reporting views. Provide a live reporting view for credit balances. Keep credentials outside version control.

## Target deployment layout

```text
infrastructure/grafana/
├── provisioning/
│   ├── datasources/
│   └── dashboards/
└── dashboards/
    ├── overview.json
    ├── users.json
    ├── prompts.json
    ├── executions.json
    ├── financial.json
    ├── search.json
    ├── discovery.json
    ├── email.json
    └── ai-processing.json
```

## Acceptance checks

- Start a clean Compose environment. All nine dashboards load without manual imports.
- Confirm a Keycloak admin can view analytics and a regular user cannot access dashboards or data queries, even by direct URL.
- Query an approved view with the Grafana database account. Verify writes and direct reads of raw events, private executions and credential tables fail.
