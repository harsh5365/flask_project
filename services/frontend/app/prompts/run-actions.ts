"use server";

import { revalidatePath } from "next/cache";
import { request } from "../request";
import type { Estimate, Settings, Run } from "./run-types";

const uuid = /^[a-f0-9-]{36}$/;

export async function updateProviderKey(provider: string, key: string | null): Promise<boolean> {
  if (typeof provider !== "string" || !/^[a-z]+$/.test(provider)) return false;
  if (key !== null && (typeof key !== "string" || !/^[!-~]{12,1024}$/.test(key))) return false;
  const result = await request("/runs/keys/" + provider, key === null ?
    { method: "DELETE" } : { method: "PUT", headers: { "X-Provider-Key": key } });
  if (result.ok) revalidatePath("/prompts");
  return result.ok;
}

export async function savePreferences(prompt: string, settings: Settings): Promise<boolean> {
  if (!uuid.test(prompt)) return false;
  const result = await request("/runs/settings?prompt=" + prompt, {
    method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(settings),
  });
  if (result.ok) revalidatePath("/prompts");
  return result.ok;
}

export async function history(prompt: string, offset: number): Promise<Run[]> {
  if (!uuid.test(prompt) || !Number.isSafeInteger(offset) || offset < 0) return [];
  return (await request(`/runs?prompt=${prompt}&offset=${offset}`)).json();
}

export async function estimateRun(prompt_id: string, version: number, inputs: Record<string, string>,
  settings: Settings): Promise<Estimate> {
  const response = await request("/runs/estimate", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ prompt_id, version, inputs, settings }),
  });
  if (response.ok) return response.json();
  const { detail }: { detail: unknown } = await response.json();
  return { error: typeof detail === "string" ? detail : "Check the variables and model settings." };
}

export async function submitRun(prompt_id: string, version: number, inputs: Record<string, string>,
  settings: Settings): Promise<{ id?: string; error?: string }> {
  const response = await request("/runs", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ prompt_id, version, inputs, settings }),
  });
  if (!response.ok) {
    const { detail }: { detail: unknown } = await response.json();
    return { error: typeof detail === "string" ? detail : "Check the variables and model settings." };
  }
  revalidatePath("/prompts");
  return response.json();
}

export async function changeRun(id: string, operation: "cancel" | "delete"): Promise<boolean> {
  if (typeof id !== "string" || !uuid.test(id) || !["cancel", "delete"].includes(operation)) return false;
  const response = await request(operation === "cancel" ? `/runs/${id}/cancel` : `/runs/${id}`, {
    method: operation === "cancel" ? "POST" : "DELETE",
  });
  if (response.ok) revalidatePath("/prompts");
  return response.ok;
}
