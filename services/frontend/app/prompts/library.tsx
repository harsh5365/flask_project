"use client";

import { useState } from "react";
import { ArrowRight, Files, Globe2, LockKeyhole, Plus } from "lucide-react";
import type { Discovery, LibraryItem } from "./types";

export default function Library({ items, section, query, collections, selected, discovery, sort, category = "", creator = "" }: {
  discovery?: Omit<Discovery, "items">;
  sort?: string;
  category?: string;
  creator?: string;
  items: (LibraryItem & Partial<Discovery["items"][number]>)[];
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
      {discovery ? (
        <>
          <nav className="filters" aria-label="Explore filters">
            {query && <a aria-current={section === "search" ? "page" : undefined}
              href={`/prompts?view=search&q=${encodeURIComponent(query)}`}>All results</a>}
            {Object.entries({
              recent: "Recently published", trending: "Trending", starred: "Most starred",
              executed: "Most executed", featured: "Featured",
            }).map(([rank, label]) => (
              <a key={rank} aria-current={sort === rank ? "page" : undefined}
                href={`/prompts?${new URLSearchParams({
                  view: rank === "featured" ? "featured" : "explore", rank, q: query, category, creator,
                })}`}>{label}</a>
            ))}
          </nav>
          {shared && <div className="discovery-controls">
            <label>Category
              <select value={category} onChange={event => {
                const url = new URL(window.location.href);
                url.searchParams.set("category", event.target.value);
                window.location.assign(url);
              }}>
                <option value="">All public categories</option>
                {discovery.categories.map(name => <option key={name}>{name}</option>)}
              </select>
            </label>
            {sort === "trending" && <small>Stars and successful public runs in the past 7 days</small>}
          </div>}
          {creator && <a href="/prompts?view=explore">By {creator} · Clear filter</a>}
          {discovery.degraded && <p>Semantic search is unavailable. Showing text matches.</p>}
          {!!discovery.creators.length && <nav className="filters" aria-label="Matching creators">
            <strong>Creators</strong>
            {discovery.creators.map(name => <a key={name}
              href={`/prompts?view=search&creator=${encodeURIComponent(name)}`}>{name}</a>)}
          </nav>}
          {!!discovery.collections.length && <nav className="filters" aria-label="Matching collections">
            <strong>Your collections</strong>
            {discovery.collections.map(name => <a key={name}
              href={`/prompts?view=saved&collection=${encodeURIComponent(name)}`}>{name}</a>)}
          </nav>}
        </>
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
            {item.creator && <small>By {item.creator}</small>}
            {item.category && <small>{item.category}</small>}
            {item.public && item.stars !== undefined && (
              <small>{item.stars} stars · {item.runs} runs{sort === "trending" && ` · ${item.trending} in 7 days`}</small>
            )}
            {item.public && <small className="open-prompt">Open &amp; run <ArrowRight /></small>}
            {item.tags.length > 0 && <span>{item.tags.map(tag => <small key={tag}>{tag}</small>)}</span>}
          </a>
        ))}
        {!matches.length && !discovery?.collections.length && (
          <div className="empty">
            <Files />
            <strong>{term || query ? "No matches" : "No prompts yet"}</strong>
            {term || query ? "Try a different search. Other people’s private prompts are hidden." :
              shared ? "Only public prompts appear here." :
              section === "saved" ? "Open a prompt to bookmark it or add it to a collection." : "Create your first prompt to get started."}
          </div>
        )}
      </div>
    </section>
  );
}
