# Search and discovery

[Project status](../../status.md) · [Requirements and acceptance checks](../requirements/discovery.md)

**3 of 3 requirements verified.**

- [x] **DIS-01** The [indexing worker](../../services/web/src/app/modules/prompts/jobs.py) saves the model’s free-form category for each indexed revision. [Elasticsearch](../../services/web/src/app/modules/prompts/repositories/elastic_index.py) combines keyword and summary vector scores. [Index smoke](../../tests/index_smoke.py) checks tags, version ordering, private visibility and paraphrase retrieval.
- [x] **DIS-02** [Header search](../../services/frontend/app/prompts/global-search.tsx) suggests prompts, creator handles and personal collections. Press Enter for hybrid results. The [repository](../../services/web/src/app/modules/prompts/repositories/sql_prompt_repository.py) checks current permissions and version before returning cards. Collections disappear when their last accessible prompt becomes private.
- [x] **DIS-03** [Explore](../../services/frontend/app/prompts/library.tsx) browses current public categories and ranks public prompts by publication, stars, runs, seven-day activity or admin selection. Run counters contain no account IDs, inputs or outputs.

## Acceptance check

The [live discovery test](../../services/web/tests/test_visibility.py) indexed public and private interview practice prompts in a disposable index. A literal query and a paraphrase returned both for the owner and only the public prompt for a second account. A phrase returned by a local Qwen run yielded no matches. PostgreSQL tests cover creator and collection visibility, category filtering, ranking order, expiration, stale results and revocation. The [Compose smoke test](../../tests/compose_smoke.py) checks the signed-in UI and ranking endpoints.
