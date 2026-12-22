"use server";

import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { request } from "../request";
import type { Prompt } from "./types";

export async function save(id: string | null, _: string, form: FormData): Promise<string> {
  if (id !== null && !/^[a-f0-9-]{36}$/.test(id)) return "Invalid prompt.";
  const roles = form.getAll("role");
  const messages = form.getAll("content").map((content, i) => ({ role: roles[i], content }));
  const tags = String(form.get("tags") || "").split(",").map(tag => tag.trim()).filter(Boolean);
  const response = await request(id ? "/prompts/" + id : "/prompts", {
    method: id ? "PUT" : "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title: form.get("title"), messages, tags,
      public: form.has("public"), note: form.get("note") || null,
    }),
  });
  if (response.status === 422) return "Check the title and messages for blank text. Use up to 20 tags of 50 characters each and 12,000 characters across messages.";
  if (response.status === 404) return "You can no longer edit this prompt.";
  const result: Prompt = await response.json();
  revalidatePath("/prompts");
  redirect("/prompts?id=" + result.id);
}

export async function restore(id: string, version: number) {
  if (!/^[a-f0-9-]{36}$/.test(id) || !Number.isSafeInteger(version)) return;
  const response = await request(`/prompts/${id}/versions/${version}/restore`, { method: "POST" });
  if (!response.ok) redirect("/prompts");
  revalidatePath("/prompts");
  redirect("/prompts?id=" + id);
}

export type PromptOperation = "bookmark" | "remove" | "fork" | "run" | "star" | "unstar" | "report";

export async function applyVersionAction(
  id: string,
  version: number,
  operation: PromptOperation,
  values: Record<string, string>,
): Promise<{ error?: string; output?: string }> {
  if (typeof id !== "string" || !/^[a-f0-9-]{36}$/.test(id) || !Number.isSafeInteger(version)) {
    return { error: "Invalid prompt." };
  }
  const path = `/prompts/${id}`;
  const revision = `${path}/versions/${version}`;
  if (operation === "run") {
    const response = await request(revision + "/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(values),
      signal: AbortSignal.timeout(130000),
    });
    if (response.status === 503) return { error: "Local model unavailable." };
    if (response.status === 422) return { error: "Check the variables and message length." };
    if (!response.ok) return { error: "Prompt unavailable." };
    const result: { output: string } = await response.json();
    return result;
  }
  if (operation === "fork") {
    const response = await request(revision + "/fork", { method: "POST" });
    if (!response.ok) return { error: "Prompt unavailable." };
    const fork: Prompt = await response.json();
    revalidatePath("/prompts");
    redirect("/prompts?id=" + fork.id);
  }
  let response: Response;
  if (operation === "star" || operation === "unstar") {
    response = await request(path + "/star", { method: operation === "star" ? "PUT" : "DELETE" });
  } else if (operation === "report") {
    if (typeof values.reason !== "string" || !values.reason.trim() || values.reason.length > 1000) {
      return { error: "Enter a reason of up to 1,000 characters." };
    }
    response = await request(revision + "/report", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reason: values.reason.trim() }),
    });
  } else if (operation === "bookmark" || operation === "remove") {
    const collection = values.collection ?? "bookmarks";
    if (typeof collection !== "string" || !collection.trim() || collection.length > 100) {
      return { error: "Enter a collection name of up to 100 characters." };
    }
    response = await request(`${path}/saved?collection=${encodeURIComponent(collection)}`, {
      method: operation === "bookmark" ? "PUT" : "DELETE",
    });
  } else {
    return { error: "Invalid action." };
  }
  if (!response.ok) return { error: "Prompt unavailable." };
  revalidatePath("/prompts");
  return {};
}
