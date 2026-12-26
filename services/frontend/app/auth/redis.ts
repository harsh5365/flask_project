import "server-only";
import { createClient } from "redis";

function connect() {
  const path = process.env.SESSION_REDIS_SOCKET;
  const options = { connectTimeout: 3000, reconnectStrategy: false } as const;
  const client = createClient({
    ...(path
      ? { socket: { ...options, path } }
      : { socket: options, url: process.env.SESSION_REDIS_URL ?? "redis://127.0.0.1:6380" }),
    disableOfflineQueue: true,
  });
  client.on("error", (error) => console.error("Session Redis error", error.name));
  return client.connect();
}

let connection: ReturnType<typeof connect> | undefined;

export async function redis() {
  const current = connection;
  if (current && !(await current).isReady && current === connection) connection = undefined;
  return connection ??= connect().catch((error) => {
    connection = undefined;
    throw error;
  });
}
