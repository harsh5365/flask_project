import Library from "./library";
import { Header } from "../shell";
import { notFound } from "next/navigation";
import { request } from "../request";
import Editor from "./editor";
import type { Prompt } from "./types";

export default async function Prompts({ searchParams }: PageProps<"/prompts">) {
  const { id, view } = await searchParams;
  const section = view === "saved" || view === "explore" || view === "featured" ? view : "mine";
  const mine: Prompt[] = await (await request("/prompts/mine")).json();
  const saved: Prompt[] = await (await request("/prompts/saved")).json();
  const items: Prompt[] = section === "mine" ? mine : section === "saved" ? saved :
    await (await request("/prompts/explore?featured=" + (section === "featured"))).json();
  let history: Prompt[] = [];
  if (id !== undefined) {
    if (typeof id !== "string" || !/^[a-f0-9-]{36}$/.test(id)) notFound();
    const response = await request(`/prompts/${id}/versions`);
    if (!response.ok) notFound();
    history = await response.json();
  }
  return (
    <>
      <Header />
      <main className="studio">
        <Library
          id={id}
          section={section}
          items={items.map(({ id, title, tags, version, public: shared }) => ({
            id,
            title,
            tags,
            version,
            public: shared,
          }))}
        />
        <Editor
          key={`${id}-${history[0]?.version}`}
          history={history}
          bookmarked={saved.some((p) => p.id === id)}
          editable={!id || mine.some((p) => p.id === id)}
        />
      </main>
    </>
  );
}
