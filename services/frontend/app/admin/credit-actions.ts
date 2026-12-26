"use server";

import { revalidatePath } from "next/cache";
import { request } from "../request";

export async function savePolicy(_: string, form: FormData) {
  const values = ["signup", "rate", "cap"].map(key => String(form.get(key)));
  const period = form.get("period");
  if (!values.every(v => /^\d+$/.test(v) && Number(v) <= 1_000_000_000) ||
    (period !== "monthly" && period !== "lifetime")) return "Check the amounts and budget period.";
  const [signup, rate, cap] = values.map(Number);
  await request("/admin/credits", { method: "PUT", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ signup, rate, cap, period }) });
  revalidatePath("/admin");
  revalidatePath("/prompts");
  return "Credit policy saved.";
}

export async function grant(account: string, id: string, amount: number) {
  if (!/^[a-f0-9-]{36}$/i.test(id) || !/^[a-f0-9-]{36}$/i.test(account) ||
    !Number.isSafeInteger(amount) || amount <= 0) throw new Error("Invalid grant");
  const response = await request(`/admin/grants/${id}?account=${account}&amount=${amount}`, { method: "PUT" });
  revalidatePath("/admin");
  revalidatePath("/prompts");
  return String(await response.json());
}

export async function changeModel(_: string, data: FormData) {
  const model = String(data.get("model"));
  if (!/^[a-z0-9][a-z0-9.-]*$/i.test(model)) return "Invalid model.";
  await request(`/admin/models/${model}?enabled=${data.get("enabled") === "true"}`, { method: "PUT" });
  revalidatePath("/admin");
  revalidatePath("/prompts");
  return "Updated.";
}
