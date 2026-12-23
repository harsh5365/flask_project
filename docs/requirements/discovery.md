# Search and discovery

[Requirements](../../requirements.md) · [Access](access.md) · [Indexing architecture](architecture.md)

- **DIS-01** Combine Elasticsearch keyword and vector search. Generate a summary and category from the current prompt with AI. Embed the summary for semantic matching. Keep user tags separate from the generated category.
- **DIS-02** Search public prompts, the viewer's private prompts, creators and accessible collections. Keep previous versions in prompt history. Exclude execution responses from search.
- **DIS-03** Explore lists trending, most starred, most executed, recently published and admin-curated public prompts. Allow category browsing. Display aggregate rankings without exposing individual usage.

## Discovery rules

- The model chooses a short, free-form category for each revision. The category menu uses current public revisions only.
- Creator results use the Keycloak username and require at least one visible prompt. Collections keep their existing personal visibility. A collection name is searchable only by its owner while it contains an accessible prompt.
- Trending gives one point to each active star added in the last seven days and one point to each successful public run in that window. Runs are counted in hourly buckets. Most starred and most executed use all-time totals. Private runs never contribute.
- Publishing or republishing starts the publication clock. Subsequent public edits preserve it. Ties use newest publication first, then prompt ID.

## Acceptance check

Index a public interview practice prompt, a private equivalent and an execution containing a unique phrase. Test a literal keyword and a paraphrase. Only the owner can find the private prompt. The response phrase alone yields no match.
