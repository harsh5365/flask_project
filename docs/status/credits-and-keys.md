# Credits and personal keys

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/credits-and-keys.md)

[Admin endpoints](../../services/web/src/app/modules/access/admin_controller.py) persist retry-safe grants and platform model eligibility. Platform dispatch stays disabled by default. Admin limit controls and the production policy remain pending.

- [ ] **FND-01** Create a wallet and ledger. Grant once per verified Keycloak account. Add admin grants, spending caps and eligible model settings. Confirm amounts under OPEN-01.
- [ ] **FND-02** Execution records the funding source and never retries with another source. The [editor](../../services/frontend/app/prompts/run-funding.tsx) offers personal keys and eligible platform credits, displays the balance and estimated cost, and blocks unaffordable submissions. The API defaults omitted funding to personal for existing clients. Production platform funding remains disabled.
- [ ] **FND-03** [Settlement](../../services/web/src/app/modules/execution/repositories/charges.py) passes [competing reservation, cancellation and retry tests](../../services/web/tests/test_execution.py) with injected limits. Production cap settings and reset policy await OPEN-01.
- [ ] **FND-04** [Run settings](../../services/frontend/app/prompts/run-settings.tsx) supports encrypted storage, masked identifiers, replacement and removal for seven providers. [Tests](../../services/web/tests/test_execution.py) cover isolation and queued cancellation. Format checks run on save. Provider authentication occurs on dispatch. Dedicated validation remains open. OPEN-02 confirms queued cancellation on replacement or removal.
