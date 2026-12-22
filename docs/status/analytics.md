# Admin analytics

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/analytics.md)

- [ ] **ANA-01** Gate platform and account reporting in the UI and API by Keycloak admin role. Test direct requests as an ordinary user.
- [ ] **ANA-02** Group creation and execution by category. Verify Alice owns one prompt and Bob accounts for both runs.
- [ ] **ANA-03** Expose metadata only. Verify admin reports and Explore cannot reveal runner inputs or responses.
- [ ] **ANA-04** Build Overview, Users, Prompts, Execution, Financial, Search, Discovery, Email and AI processing dashboards. Test each through [Grafana provisioning](analytics/grafana.md).
- [ ] **ANA-05** Add an account selector and verify all ten PRD information groups, including read-only moderation history.
- [ ] **ANA-06** Correlate sign-in, search, click, bookmark, run and fork events. Inspect the resulting timeline for ordering and sensitive data.
- [ ] **ANA-07** Connect live and scheduled reporting to [metric targets](analytics/metrics.md). Measure delay from product action to visible dashboard update.
