# Prompt execution

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/execution.md)

- [ ] **RUN-01** Save provider, model, token limit and supported temperature settings. Implement OpenAI and Anthropic adapters. Bind each request to an authorized version and supplied values before dispatch.
- [ ] **RUN-02** Stream live output and queue durable background runs. Test cancellation before dispatch and during supported streams. Preserve partial output and settle consumed usage.
- [ ] **RUN-03** Add runner-only history with version, inputs, output, settings, status, timing, tokens and estimated cost. Test deletion, configurable expiry (OPEN-04) and denial to other users including admins.
- [ ] **RUN-04** Fail fast on invalid credentials. Back off on rate limits and bound safe retries. Simulate worker interruption and ambiguous timeouts. Verify no duplicate submissions or charges.
