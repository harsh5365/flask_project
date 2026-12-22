# Credits and personal keys

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/credits-and-keys.md)

[Admin endpoints](../../services/web/src/app/modules/access/admin_controller.py) persist retry-safe grants and platform model eligibility. Paid dispatch and spending controls remain pending.

- [ ] **FND-01** Create a wallet and ledger. Grant once per verified Keycloak account. Add admin grants, spending caps and eligible model settings. Confirm amounts under OPEN-01.
- [ ] **FND-02** Require the runner to select platform credits or a personal key. Persist the choice and reject failures without switching sources.
- [ ] **FND-03** Reserve credits atomically against balance and cap. Reconcile actual usage once and release excess on completion or cancellation. Test competing requests and retries.
- [ ] **FND-04** Add validation, replacement and removal for both providers’ keys. Encrypt in PostgreSQL with separate key management. Mask identifiers and test queued changes after OPEN-02.
