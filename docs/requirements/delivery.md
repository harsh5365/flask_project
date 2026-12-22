# Email delivery

[Requirements](../../requirements.md) · [Open decisions](open-decisions.md)

- **EML-01** Let the runner opt into delivery of a complete generated response or a link to the result. Support both the runner's own address and other addresses they specify.
- **EML-02** Treat email as a separate delivery operation. Retry a failed send independently while preserving the original execution outcome.

## Acceptance check

Simulate a failed email after successful generation. Retry delivery and verify one provider execution and one usage charge. Test both formats with self and external recipients. External link access rules remain open.
