import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { buildEndSessionUrl } from "openid-client";
import { client, lookup, origin } from "./auth/session";

export const dynamic = "force-dynamic";

type Task = { id: number; title: string; completed: boolean };
type Account = { issuer: string; subject: string; admin: boolean };

async function request(path: string, options: RequestInit = {}) {
  const session = await lookup("session");
  if (!session) redirect("/");
  const api = process.env.API_URL || "http://127.0.0.1:8000";
  const headers = new Headers(options.headers);
  headers.set("Authorization", "Bearer " + session.access);
  const response = await fetch(api + path, {
    cache: "no-store",
    signal: AbortSignal.timeout(5000),
    ...options,
    headers,
  });
  if (response.status === 401) redirect("/auth/login");
  if (!response.ok && !(path === "/me" && response.status === 403)) throw new Error("Task request failed");
  return response;
}

async function addTask(data: FormData) {
  "use server";
  const value = data.get("title");
  if (typeof value !== "string") return;
  const title = value.trim();
  if (!title || title.length > 200) return;
  await request("/tasks", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  revalidatePath("/");
}

async function removeTask(id: number) {
  "use server";
  if (!Number.isSafeInteger(id)) return;
  await request("/tasks/" + id, { method: "DELETE" });
  revalidatePath("/");
}

async function logout() {
  "use server";
  await lookup("session", true);
  await lookup("login", true);
  redirect(buildEndSessionUrl(client, { post_logout_redirect_uri: origin + "/" }).href);
}

export default async function Home({ searchParams }: PageProps<"/">) {
  const session = await lookup("session");
  if (!session) {
    return (
      <main className="welcome">
        <h1>Prompt Manager</h1>
        <p>Log in or create an account with Keycloak.</p>
        {(await searchParams).login === "failed" && <p role="alert">We couldn’t sign you in. Please try again.</p>}
        <nav aria-label="Account">
          <a href="/auth/login">Log in</a>
          <a href="/auth/login?signup=1">Sign up</a>
        </nav>
      </main>
    );
  }
  const account = await request("/me");
  const signOut = <form action={logout}><span>{session.name}</span><button>Sign out</button></form>;
  if (account.status === 403) {
    return <main><h1>Application access required</h1>{signOut}</main>;
  }
  const { admin }: Account = await account.json();
  const tasks: Task[] = await (await request("/tasks")).json();
  return (
    <main>
      {signOut}
      <h1>Shared tasks</h1>
      <form action={addTask}>
        <input name="title" aria-label="New task" placeholder="What needs doing?"
          maxLength={200} required pattern=".*\S.*" />
        <button>Add task</button>
      </form>
      <ul>
        {tasks.map(({ id, title }) => (
          <li key={id}>
            <span>{title}</span>
            {admin && <form action={removeTask.bind(null, id)}>
              <button aria-label={"Delete " + title}>Delete</button>
            </form>}
          </li>
        ))}
      </ul>
      {!tasks.length && <p>Your list is empty.</p>}
    </main>
  );
}
