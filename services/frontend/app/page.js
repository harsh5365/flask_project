import { revalidatePath } from "next/cache";

export const dynamic = "force-dynamic";

async function request(path = "", options = {}) {
  const api = process.env.API_URL || "http://127.0.0.1:8000";
  const response = await fetch(api + "/tasks" + path, {
    cache: "no-store",
    signal: AbortSignal.timeout(5000),
    ...options,
  });
  if (!response.ok) throw new Error("Task request failed");
  return response;
}

async function addTask(data) {
  "use server";
  const title = data.get("title")?.trim();
  if (!title || title.length > 200) return;
  await request("", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  revalidatePath("/");
}

async function removeTask(id) {
  "use server";
  if (!Number.isSafeInteger(id)) return;
  await request("/" + id, { method: "DELETE" });
  revalidatePath("/");
}

export default async function Home() {
  const tasks = await (await request()).json();
  return (
    <main>
      <h1>My tasks</h1>
      <form action={addTask}>
        <input name="title" aria-label="New task" placeholder="What needs doing?"
          maxLength={200} required pattern=".*\S.*" />
        <button>Add task</button>
      </form>
      <ul>
        {tasks.map(({ id, title }) => (
          <li key={id}>
            <span>{title}</span>
            <form action={removeTask.bind(null, id)}>
              <button aria-label={"Delete " + title}>Delete</button>
            </form>
          </li>
        ))}
      </ul>
      {!tasks.length && <p>Your list is empty.</p>}
    </main>
  );
}
