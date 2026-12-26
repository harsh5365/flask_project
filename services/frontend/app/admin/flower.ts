import "server-only";
import { get } from "node:http";
import type { Job } from "./job-history";

type Task = {
  name: string | null;
  state: string;
  worker: string | null;
  timestamp: number;
  received: number | null;
  started: number | null;
  retries: number | null;
  runtime: number | null;
};

// Keep arguments, results and tracebacks on the server.
export async function recentJobs(): Promise<Job[] | null> {
  try {
    const response = await new Promise<import("node:http").IncomingMessage>((resolve, reject) => {
      get({
        socketPath: "/run/flower/flower.sock",
        path: "/api/tasks?limit=200",
        signal: AbortSignal.timeout(2000),
      }, resolve).on("error", reject);
    });
    if (response.statusCode !== 200) {
      response.destroy();
      return null;
    }
    const chunks: Buffer[] = [];
    for await (const chunk of response) chunks.push(chunk);
    const tasks: Record<string, Task> = JSON.parse(Buffer.concat(chunks).toString());
    return Object.entries(tasks).map(([id, task]) => ({
      id,
      name: task.name ?? "Unknown",
      state: task.state,
      worker: task.worker?.split("@")[0] ?? "—",
      updated: task.timestamp * 1000,
      received: task.received ? task.received * 1000 : null,
      started: task.started ? task.started * 1000 : null,
      retries: task.retries ?? 0,
      runtime: task.runtime,
    })).sort((a, b) => b.updated - a.updated);
  } catch {
    return null;
  }
}
