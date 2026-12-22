"use client";

import { useState } from "react";
import { ArrowRight, Files, Globe2, LockKeyhole, Plus } from "lucide-react";
import type { LibraryItem } from "./types";

export default function Library({ items, section, query, collections, selected }: {
  items: LibraryItem[];
  section: "mine" | "saved" | "explore" | "featured" | "search";
  query: string;
  collections: string[];
  selected: string;
}) {
  const shared = section === "explore" || section === "featured";
  const title = section === "search" ? "Search results" : shared ? "Explore" : section === "saved" ? "Bookmarks" : "My prompts";
  const [filter, setFilter] = useState("");
  const term = filter.trim().toLowerCase();
  const matches = term ? items.filter((item) =>
    [item.title, ...item.tags].some((value) => value.toLowerCase().includes(term)),
  ) : items;

  return (
    <section className="workspace library">
      <div className="toolbar">
        <h1>{title}</h1>
        <a className="primary" href="/prompts?view=new"><Plus /> New prompt</a>
      </div>
      {section === "saved" && (
        <nav className="filters collections" aria-label="Personal collections">
          {["bookmarks", ...collections].map((name) => (
            <a key={name} aria-current={selected === name ? "page" : undefined}
              href={`/prompts?view=saved&collection=${encodeURIComponent(name)}`}>
              {name === "bookmarks" ? "Bookmarks" : name}
            </a>
          ))}
        </nav>
      )}
      {shared || section === "search" ? (
        <nav className="filters" aria-label="Explore filters">
          {query && <a aria-current={section === "search" ? "page" : undefined}
            href={`/prompts?view=search&q=${encodeURIComponent(query)}`}>All results</a>}
          <a aria-current={section === "explore" ? "page" : undefined}
            href={`/prompts?view=explore&q=${encodeURIComponent(query)}`}>All public</a>
          <a aria-current={section === "featured" ? "page" : undefined}
            href={`/prompts?view=featured&q=${encodeURIComponent(query)}`}>Featured</a>
        </nav>
      ) : (
        <input type="search" placeholder="Filter by title or tag" aria-label={`Filter ${title}`}
          value={filter} onChange={(event) => setFilter(event.target.value)} />
      )}
      <p role="status">
        {matches.length} {matches.length === 1 ? "prompt" : "prompts"}{query && ` for “${query}”`}
      </p>
      <div className="prompt-list">
        {matches.map((item) => (
          <a key={item.id} href={`/prompts?view=${section}&id=${item.id}`}>
            <strong>{item.title}</strong>
            <small>
              {item.public ? <Globe2 /> : <LockKeyhole />}
              {item.public ? "Public" : "Private"} · v{item.version}
            </small>
            {item.public && <small className="open-prompt">Open &amp; run <ArrowRight /></small>}
            {item.tags.length > 0 && <span>{item.tags.map(tag => <small key={tag}>{tag}</small>)}</span>}
          </a>
        ))}
        {!matches.length && (
          <div className="empty">
            <Files />
            <strong>{term || query ? "No matches" : "No prompts yet"}</strong>
            {term || query ? "Try a different title or tag. Other people’s private prompts are hidden." :
              shared ? "Only public prompts appear here." :
              section === "saved" ? "Open a prompt to bookmark it or add it to a collection." : "Create your first prompt to get started."}
          </div>
        )}
      </div>
    </section>
  );
}
