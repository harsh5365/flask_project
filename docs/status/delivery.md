# Email delivery

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/delivery.md)

- [ ] **EML-01** Add opt-in delivery of full responses or result links to self or specified recipients. Test all four combinations under OPEN-03 rules. Require Keycloak for application access.
- [ ] **EML-02** Persist delivery attempts separately from runs. Retry a failed send on the email queue. Verify the successful run, provider call count and charge are unchanged.
