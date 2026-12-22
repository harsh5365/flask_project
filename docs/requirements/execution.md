# Prompt execution

[Requirements](../../requirements.md) · [Funding](credits-and-keys.md) · [Email](delivery.md)

- **RUN-01** Support [OpenAI](https://developers.openai.com/api/docs/guides/text) and [Anthropic Claude](https://platform.claude.com/docs/en/api/messages/create). Let users save provider, model, maximum output tokens and temperature where supported. Bind each run to the selected immutable version and supplied variable values.
- **RUN-02** Offer live streaming and background execution. A user can cancel queued jobs and stop active streams where supported. Preserve available partial output and settle consumed usage.
- **RUN-03** Keep private history for the runner with version, inputs, response, settings, status, timestamps, duration, token usage and estimated cost. Support individual deletion and configurable retention.
- **RUN-04** Fail immediately on invalid credentials. Back off on rate limits and limit retries during outages when resubmission is safe. Avoid automatic resubmission after an ambiguous timeout. Recover interrupted jobs without duplicate charges.

## Acceptance check

Queue version 2, then save version 3 before the worker starts. Verify that the provider receives version 2 with the submitted values. Simulate a timeout after submission and verify that recovery does not send a second request or duplicate the charge.
