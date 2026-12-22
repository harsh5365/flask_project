import { notFound } from "next/navigation";
import { request } from "../request";
import Editor from "./editor";
import type { Prompt } from "./types";

export default async function Prompts({ searchParams }: PageProps<"/prompts">) {
  const { id } = await searchParams;
  const mine: Prompt[] = await (await request("/prompts/mine")).json();
  let history: Prompt[] = [];
  if (id !== undefined) {
    if (typeof id !== "string" || !/^[a-f0-9-]{36}$/.test(id)) notFound();
    const response = await request(`/prompts/${id}/versions`);
    if (!response.ok) notFound();
    history = await response.json();
  }
  return (
    <main className="studio">
      <aside>
        <a href="/">← Home</a>
        <h1>My prompts</h1>
        <a href="/prompts">+ New prompt</a>
        <nav aria-label="My prompts">
          {mine.map(p => (
            <a key={p.id} href={`/prompts?id=${p.id}`} aria-current={id === p.id ? "page" : undefined}>
              {p.title}
              <small>v{p.version} · {p.public ? "Public" : "Private"}</small>
            </a>
          ))}
        </nav>
      </aside>
      <Editor key={`${id}-${history[0]?.version}`} history={history}
        editable={!id || mine.some(p => p.id === id)} />
    </main>
  );
}
