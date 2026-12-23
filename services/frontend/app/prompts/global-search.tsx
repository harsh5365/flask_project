"use client";

import { useEffect, useRef, useState } from "react";
import { ArrowRight, Compass, FileText, Search, Star } from "lucide-react";
import type { Discovery } from "./types";

export default function GlobalSearch({ initialQuery }: { initialQuery: string }) {
  const container = useRef<HTMLElement>(null);
  const input = useRef<HTMLInputElement>(null);
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState(initialQuery);
  const term = query.trim();

  useEffect(() => {
    function shortcut(event: KeyboardEvent) {
      if (event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey || event.defaultPrevented) return;
      if (event.target instanceof Element && event.target.closest("input, textarea, select, [contenteditable]")) return;
      event.preventDefault();
      input.current?.focus();
      input.current?.select();
    }
    document.addEventListener("keydown", shortcut);
    return () => document.removeEventListener("keydown", shortcut);
  }, []);

  useEffect(() => {
    if (!open) return;
    // An input can blur before the browser dispatches a link's click.
    function dismissOutside(event: Event) {
      if (event.target instanceof Node && !container.current?.contains(event.target)) {
        setOpen(false);
      }
    }
    document.addEventListener("pointerdown", dismissOutside, true);
    document.addEventListener("focusin", dismissOutside, true);
    return () => {
      document.removeEventListener("pointerdown", dismissOutside, true);
      document.removeEventListener("focusin", dismissOutside, true);
    };
  }, [open]);

  const [results, setResults] = useState<Discovery | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!open || !term) return;
    const controller = new AbortController();
    const { signal } = controller;
    const timer = window.setTimeout(async () => {
      const params = new URLSearchParams({ q: term });
      try {
        const response = await fetch(`/prompts/search?${params}`, { signal, cache: "no-store" });
        if (!response.ok || response.redirected) throw new Error("Search failed");
        const data: Discovery = await response.json();
        if (!signal.aborted) setResults(data);
      } catch {
        if (!signal.aborted) setFailed(true);
      }
    }, 300);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [open, term]);

  return (
    <search ref={container} className="global-search"
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          event.preventDefault();
          input.current?.focus();
          setOpen(false);
        }
        if (event.key === "ArrowDown" || event.key === "ArrowUp") {
          const options = Array.from(event.currentTarget.querySelectorAll<HTMLElement>("input[type=search], a"));
          const index = options.indexOf(event.target as HTMLElement);
          event.preventDefault();
          setOpen(true);
          options[(index + (event.key === "ArrowDown" ? 1 : -1) + options.length) % options.length]?.focus();
        }
      }}
    >
      <form action="/prompts" method="get" className="search">
        <input type="hidden" name="view" value="search" />
        <Search aria-hidden="true" />
        <input ref={input} name="q" type="search" maxLength={500} autoComplete="off" spellCheck={false}
          placeholder="Prompts, creators, collections" aria-label="Search your prompts and public prompts"
          aria-keyshortcuts="/" value={query}
          onFocus={() => setOpen(true)} onClick={() => setOpen(true)}
          onChange={(event) => {
            const value = event.target.value;
            if (value.trim() !== term) {
              setResults(null);
              setFailed(false);
            }
            setQuery(value);
            setOpen(true);
          }}
        />
        {!query && <kbd>/</kbd>}
      </form>
      {open && (
        <div className="suggestions">
          {!term && <strong className="browse-label">Browse public prompts</strong>}
          {term && <a href={`/prompts?view=search&q=${encodeURIComponent(term)}`}>
            <Search /><span>Search for “{term}”</span><ArrowRight />
          </a>}
          {term && <div role="status">
            {failed ? "Search failed. Try again or sign back in." :
              !results ? "Searching…" : !results.items.length ? "Press Enter to search by meaning" :
              `${results.items.length} ${results.items.length === 1 ? "prompt" : "prompts"}`}
          </div>}
          {term && results?.creators.slice(0, 2).map(name => (
            <a key={name} href={`/prompts?view=search&creator=${encodeURIComponent(name)}`}>
              <Compass /><span>Creator · {name}</span><ArrowRight />
            </a>
          ))}
          {term && results?.collections.slice(0, 2).map(name => (
            <a key={name} href={`/prompts?view=saved&collection=${encodeURIComponent(name)}`}>
              <FileText /><span>Collection · {name}</span><ArrowRight />
            </a>
          ))}
          {term && results?.items.slice(0, 5).map((item) => (
            <a key={item.id} href={`/prompts?view=search&id=${item.id}`}>
              <FileText />
              <span>
                {item.title}
                <small>{[item.public ? "Public" : "Private", ...item.tags.slice(0, 3)].join(" · ")}</small>
              </span>
              <ArrowRight aria-hidden="true" />
            </a>
          ))}
          <a href="/prompts?view=explore">
            <Compass />
            <span>Explore all public prompts{!term && <small>Browse by category or ranking</small>}</span>
            <ArrowRight />
          </a>
          {!term && (
            <a href="/prompts?view=featured">
              <Star />
              <span>Featured<small>See prompts selected by admins</small></span>
              <ArrowRight />
            </a>
          )}
          <div className="search-help" aria-hidden="true">
            <kbd>↑</kbd><kbd>↓</kbd> Navigate <kbd>Enter</kbd> Open <kbd>Esc</kbd> Close
          </div>
        </div>
      )}
    </search>
  );
}
