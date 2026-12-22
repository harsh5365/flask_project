# Prompts and versions

[Project status](../../status.md) · [Requirements and acceptance checks](../requirements/prompts.md)

**4 of 4 requirements verified.** The [editor](../../services/frontend/app/prompts/editor.tsx) and [saved prompt controls](../../services/frontend/app/prompts/prompt-access.tsx) use the [prompt API](../../services/web/src/app/modules/prompts/controller.py) and [library API](../../services/web/src/app/modules/prompts/library_controller.py).

- [x] **PRM-01** Ordered system, user and assistant messages, tags and variables are preserved. The [input and history tests](../../services/web/tests/test_prompts.py) and [run tests](../../services/web/tests/test_visibility.py) check message order and variable substitution.
- [x] **PRM-02** Standalone prompts can belong to multiple private collections. [Bookmarks](../../services/frontend/app/prompts/library.tsx) exposes the caller’s lists. References follow the latest revision and grant no access.
- [x] **PRM-03** Each save appends a revision with an optional note. The editor highlights differences, runs older versions and restores by appending a revision.
- [x] **PRM-04** Forks retain source attribution and independent ownership after revocation. Public prompts support stars, bookmarks and private reports for a specific revision. [Visibility tests](../../services/web/tests/test_visibility.py) cover repeated requests, actor isolation and revocation.

## Acceptance check

The PostgreSQL test in [test_visibility.py](../../services/web/tests/test_visibility.py) saved one public prompt in two personal collections, edited the template and restored version 1. Both lists returned version 3. The live run used local Qwen twice with different language values on version 2. The full history remained unchanged. Chrome checks covered collection membership, browsing a collection, starring and unstarring, the report form and selecting an older version. The [Compose smoke test](../../tests/compose_smoke.py) checks the authenticated workspace.

Collections are personal and exist while they contain references. Reports are stored privately in PostgreSQL. Moderation workflows and broader collection visibility remain separate product decisions.
