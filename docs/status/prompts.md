# Prompts and versions

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/prompts.md)

The [editor](../../services/frontend/app/prompts/editor.tsx) supports ordered messages, tags, local variable preview, visibility, change notes, highlighted comparisons and restore. [API tests](../../services/web/tests/test_prompts.py) verify private defaults, ordered templates, history permissions and restore. [Compose smoke](../../tests/compose_smoke.py) checks authenticated editor rendering. The [library API](../../services/web/src/app/modules/prompts/library_controller.py) supports private named collections, bookmarks, attributed forks and local runs by version. The combined two-collection acceptance check, stars and reports remain open.

- [ ] **PRM-01** Build the prompt API and editor for ordered system, user and assistant messages, tags and template variables. Collect values at run time and preserve the original template.
- [ ] **PRM-02** Save standalone prompts and link them to multiple collections by ID. Verify references follow edits without granting access. See OPEN-07.
- [ ] **PRM-03** Append immutable revisions with optional notes. Show linear history and highlighted diffs. Run a selected revision and restore an older one as a new revision.
- [ ] **PRM-04** Fork with attribution and independent ownership. Add stars, bookmarks and reports for public prompts. Verify the fork survives a visibility change.
