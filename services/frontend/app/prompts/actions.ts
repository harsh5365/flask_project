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
