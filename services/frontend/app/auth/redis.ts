import "server-only";
import { createClient } from "redis";

function connect() {
  const client = createClient({
    url: process.env.SESSION_REDIS_URL ?? "redis://127.0.0.1:6380",
    socket: { connectTimeout: 3000, reconnectStrategy: false },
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
