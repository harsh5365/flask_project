import "server-only";
import { redirect } from "next/navigation";
import { getSession } from "./auth/session";

export async function request(path: string, options: RequestInit = {}) {
  const session = await getSession();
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
  if (path.startsWith("/admin/queues") && [409, 503].includes(response.status)) return response;
  if (path.startsWith("/admin/users?") && response.status === 503) return response;
  if (path.endsWith("/run") && response.status === 503) return response;
  if (path.startsWith("/runs") && [404, 422].includes(response.status)) return response;
  if (path.startsWith("/prompts") && [404, 422].includes(response.status)) return response;
  if (!response.ok && !(path === "/me" && response.status === 403)) throw new Error("API request failed");
  return response;
}

export async function workspaceRole() {
  const response = await request("/me");
  if (response.status === 403) return null;
  const account: { admin: boolean } = await response.json();
  return account.admin ? "admin" : "user";
}
