"use client";

import { useState } from "react";
import { Files, Globe2, LockKeyhole, Plus, Search } from "lucide-react";
import type { Prompt } from "./types";

export default function Library({
  items,
  section,
  id,
}: {
  items: Pick<Prompt, "id" | "title" | "tags" | "version" | "public">[];
  id?: string;
  section: "mine" | "saved" | "explore" | "featured";
}) {
  const sections = { mine: "My prompts", saved: "Bookmarks", explore: "Explore", featured: "Featured" };
  const [query, setQuery] = useState("");
  const matches = items.filter((p) =>
    [p.title, ...p.tags].some((s) => s.toLowerCase().includes(query.trim().toLowerCase())),
  );
  return (
    <aside>
      <div className="row">
        <select
          aria-label="Prompt library"
          value={section}
          onChange={(event) => window.location.assign("/prompts?view=" + event.target.value)}
        >
          {Object.entries(sections).map(([key, name]) => <option key={key} value={key}>{name}</option>)}
        </select>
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
      <nav aria-label={sections[section]}>
        {matches.map((p) => (
          <a key={p.id} href={`/prompts?view=${section}&id=${p.id}`} aria-current={id === p.id ? "page" : undefined}>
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
            {items.length ? "Try a different title or tag." : "This list is empty."}
          </div>
        )}
      </nav>
    </aside>
  );
}
