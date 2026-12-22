"use client";

import { useState } from "react";
import { Files, Globe2, LockKeyhole, Plus, Search } from "lucide-react";
import type { Prompt } from "./types";

export default function Library({
  items,
  id,
}: {
  items: Pick<Prompt, "id" | "title" | "tags" | "version" | "public">[];
  id?: string;
}) {
  const [query, setQuery] = useState("");
  const matches = items.filter((p) =>
    [p.title, ...p.tags].some((s) => s.toLowerCase().includes(query.trim().toLowerCase())),
  );
  return (
    <aside>
      <div className="row">
        <h2>My prompts</h2>
        <a className="square" href="/prompts" aria-label="New prompt" title="New prompt">
          <Plus />
        </a>
      </div>
      <label className="search">
        <Search />
        <input
          type="search"
          placeholder="Search titles or tags"
          aria-label="Search titles or tags"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </label>
      <nav aria-label="My prompts">
        {matches.map((p) => (
          <a key={p.id} href={`/prompts?id=${p.id}`} aria-current={id === p.id ? "page" : undefined}>
            {p.title}
            <small>
              {p.public ? <Globe2 /> : <LockKeyhole />}
              {p.public ? "Shared" : "Private"} · v{p.version}
            </small>
          </a>
        ))}
        {!matches.length && (
          <div className="empty">
            <Files />
            <strong>{items.length ? "No matches" : "No prompts yet"}</strong>
            {items.length ? "Try a different title or tag." : "Your saved prompts will appear here."}
          </div>
        )}
      </nav>
    </aside>
  );
}
