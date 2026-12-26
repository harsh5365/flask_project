"use server";

import { revalidatePath } from "next/cache";
import { request } from "../request";

export async function retryFailure(_: string, data: FormData): Promise<string> {
  const id = data.get("failure");
  if (typeof id !== "string" || !/^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(id)) {
    return "Invalid failure ID.";
  }
  const response = await request(`/admin/queues/${id}/retry`, { method: "POST" });
  if (response.status === 503) return "Queue unavailable. Check the job before retrying.";
  revalidatePath("/admin");
  return response.ok ? "Retry queued." : "This attempt is no longer eligible for retry.";
}
