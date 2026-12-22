# Search and discovery

[Project status](../../status.md) · [Requirements and acceptance checks](../../docs/requirements/discovery.md)

The [library](../../services/frontend/app/prompts/library.tsx) offers public Explore and Featured lists. [Visibility tests](../../services/web/tests/test_visibility.py) verify revocation despite stale search hits.

- [ ] **DIS-01** Summarize and categorize the current version in a worker. Store tags separately. Combine Elasticsearch keyword scores and summary vector matches. Test literal and paraphrased queries.
- [ ] **DIS-02** Search creators, accessible collections, public prompts and the viewer’s private prompts. Exclude old versions and run output. Filter stale hits before returning snippets or counts.
- [ ] **DIS-03** Build category browsing, trending, most starred, most executed, recent and admin-featured lists. Show only public prompts and aggregate activity. Finalize rankings under OPEN-07.
