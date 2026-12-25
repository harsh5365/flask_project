# Credits and personal API keys

[Requirements](../../requirements.md) · [Execution](execution.md) · [Open decisions](open-decisions.md)

- **FND-01** Grant each verified account one signup allocation in a cost-based wallet. Admins can grant additional credits, set a platform spending cap and choose eligible models.
- **FND-02** Require an explicit choice between platform credits and a personal provider key (BYOK). Never silently switch funding sources.
- **FND-03** Reserve estimated platform credits before dispatch. Reject insufficient balances and enforce the platform cap. Reconcile actual usage and release unused reservations, including after cancellation. A retry must not duplicate a charge.
- **FND-04** Allow users to add, validate, replace and remove OpenAI and Anthropic keys. Store encrypted credentials in PostgreSQL, keep encryption keys separate and display only masked identifiers.

## Personal key handling

OPEN-02 was confirmed on 2026-12-25. Replacing or removing a personal key cancels queued jobs using that key so they cannot spend against a revoked or unapproved credential. Already claimed jobs may finish. Platform runs and other users’ jobs remain independent.

## Acceptance check

Repeat account verification and confirm one grant. Submit two concurrent requests whose combined reservations exceed the balance. Only the affordable request proceeds. An invalid BYOK request spends no platform credits. Replace and remove a personal key with jobs queued. Verify that only jobs using that key are cancelled.
