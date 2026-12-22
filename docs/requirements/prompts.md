# Prompts and versions

[Requirements](../../requirements.md) · [Access](access.md)

- **PRM-01** Support ordered system, user and assistant messages with template variables such as `{{language}}`. Collect values at run time. Users can add tags.
- **PRM-02** Prompts exist independently of collections. Multiple collections can reference one prompt without copying it or granting access.
- **PRM-03** Every saved prompt edit creates an immutable version with an optional change message. Maintain one linear history. Show highlighted differences, allow execution of older versions and restore by creating a new version.
- **PRM-04** Forking creates an independently owned prompt with attribution to the original. Users can star, bookmark and report public prompts.

## Acceptance check

Place a prompt in two collections, edit its template and restore version 1. Both references show version 3. Version 2 remains unchanged, comparable and executable. Running it with different inputs creates no new prompt versions.
