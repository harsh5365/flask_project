# Credits and personal keys

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/credits-and-keys.md)

[Credit policy](../../services/web/README.md#credits) starts with zero grants, conversion rate and spending cap. Admins can choose the deployment values under OPEN-01.

- [x] **FND-01** The wallet records one grant per verified Keycloak subject, retry-safe admin grants and run activity. Admins can configure spending limits and eligible models.
- [x] **FND-02** The [editor](../../services/frontend/app/prompts/run-funding.tsx) displays available credits and estimated cost. It blocks unaffordable runs. Omitted funding defaults to personal for older clients. Dispatch never retries with another source.
- [x] **FND-03** [Settlement](../../services/web/src/app/modules/execution/repositories/charges.py) and [integration tests](../../services/web/tests/test_execution.py) cover competing reservations, cancellation, retries, private history and lifetime or monthly spending caps. Paid calls use simulated providers in tests.
- [ ] **FND-04** [Run settings](../../services/frontend/app/prompts/run-settings.tsx) supports encrypted storage, masked identifiers, replacement and removal for seven providers. [Tests](../../services/web/tests/test_execution.py) cover isolation and queued cancellation. Format checks run on save. Provider authentication occurs on dispatch. Dedicated validation remains open. OPEN-02 confirms queued cancellation on replacement or removal.
