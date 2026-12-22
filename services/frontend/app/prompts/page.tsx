import { Bookmark, Files } from "lucide-react";
import { notFound } from "next/navigation";
import { Header } from "../shell";
import { request } from "../request";
import Editor from "./editor";
import Library from "./library";
import { libraryItem, type LibraryState, type Prompt } from "./types";

async function read<T>(path: string): Promise<T> {
  const response = await request(path);
  if (!response.ok) notFound();
  return response.json();
}

export default async function Prompts({ searchParams }: PageProps<"/prompts">) {
  const { id, view, q, collection } = await searchParams;
  const searchable = view === "explore" || view === "featured" || view === "search";
  const section = searchable || view === "saved" ? view : "mine";
  const query = searchable && typeof q === "string" ? q.trim().slice(0, 500) : "";
  const selected = section === "saved" && typeof collection === "string" ? collection : "bookmarks";
  const collections = () => read<string[]>("/prompts/collections");
  let content;
  if (id !== undefined || view === "new") {
    if (id !== undefined && (typeof id !== "string" || !/^[a-f0-9-]{36}$/.test(id))) notFound();
    const [history, state, names] = id ? await Promise.all([
      read<Prompt[]>(`/prompts/${id}/versions`),
      read<LibraryState>(`/prompts/${id}/library`),
      collections(),
    ]) : [[], null, []];
    content = (
      <Editor
        key={`${id}-${history[0]?.version}`}
        history={history}
        state={state}
        collections={names}
      />
    );
  } else {
    const params = new URLSearchParams({
      q: query,
      featured: String(view === "featured"),
      include_mine: String(view === "search"),
    });
    const path = searchable ? `/prompts/explore?${params}` :
      section === "saved" ? `/prompts/saved?collection=${encodeURIComponent(selected)}` : "/prompts/mine";
    const [items, names] = await Promise.all([
      read<Prompt[]>(path), section === "saved" ? collections() : [],
    ]);
    content = <Library items={items.map(libraryItem)} section={section} query={query}
      collections={names} selected={selected} />;
  }

  return (
    <>
      <Header query={query} />
      <main className="studio">
        <aside>
          <nav aria-label="Prompt library">
            <a href="/prompts" aria-current={section === "mine" ? "page" : undefined}>
              <Files /> My prompts
            </a>
            <a href="/prompts?view=saved" aria-current={section === "saved" ? "page" : undefined}>
              <Bookmark /> Bookmarks
            </a>
          </nav>
        </aside>
        {content}
      </main>
    </>
  );
}
