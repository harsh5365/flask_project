# Search and discovery

[Requirements](../../requirements.md) · [Access](access.md) · [Indexing architecture](architecture.md)

- **DIS-01** Combine Elasticsearch keyword and vector search. Generate a summary and category from the current prompt with AI. Embed the summary for semantic matching. Keep user tags separate from the generated category.
- **DIS-02** Search public prompts, the viewer's private prompts, creators and accessible collections. Keep previous versions in prompt history. Exclude execution responses from search.
- **DIS-03** Explore lists trending, most starred, most executed, recently published and admin-curated public prompts. Allow category browsing. Display aggregate rankings without exposing individual usage.

## Acceptance check

Index a public interview practice prompt, a private equivalent and an execution containing a unique phrase. Test a literal keyword and a paraphrase. Only the owner can find the private prompt. The response phrase alone yields no match.
