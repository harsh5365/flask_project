import { randomUUID } from "node:crypto";
import { setTimeout as delay } from "node:timers/promises";
import * as oidc from "openid-client";
import type { redis } from "./redis";

export type Session = {
  name: string;
  access: string;
  refresh: string;
  expiresAt: number;
};

// Only the current lock owner can commit. XX prevents logout or expiry being
// undone by an in-flight refresh. KEEPTTL preserves the absolute session limit.
const finish = `
  if redis.call('GET', KEYS[2]) ~= ARGV[1] then return 0 end
  redis.call('DEL', KEYS[2])
  if ARGV[2] == 'delete' then return redis.call('DEL', KEYS[1]) end
  if ARGV[2] == 'release' then return 0 end
  return redis.call('SET', KEYS[1], ARGV[2], 'XX', 'KEEPTTL')
`;

export async function renew(
  store: Awaited<ReturnType<typeof redis>>,
  key: string,
  raw: string,
  client: oidc.Configuration,
): Promise<Session | undefined> {
  const lock = key + ":refresh";
  const owner = randomUUID();
  const deadline = Date.now() + 12000;
  while (Date.now() < deadline) {
    const session: Session = JSON.parse(raw);
    if (session.expiresAt > Date.now() + 60000) return session;
    if (await store.set(lock, owner, { NX: true, EX: 10 })) {
      let result = "release";
      try {
        // Another request may have refreshed or deleted this session before SET.
        if (await store.get(key) === raw) {
          const tokens = await oidc.refreshTokenGrant(client, session.refresh);
          if (!tokens.expires_in) throw new Error("Missing token lifetime");
          result = JSON.stringify({
            name: session.name,
            access: tokens.access_token,
            refresh: tokens.refresh_token ?? session.refresh,
            expiresAt: Date.now() + tokens.expires_in * 1000,
          } satisfies Session);
        }
      } catch (error) {
        if (error instanceof oidc.ResponseBodyError && error.error === "invalid_grant") {
          result = "delete";
        } else {
          throw new Error("Session renewal temporarily unavailable");
        }
      } finally {
        await store.eval(finish, { keys: [key, lock], arguments: [owner, result] });
      }
    } else {
      await delay(100);
    }
    const updated = await store.get(key);
    if (!updated) return;
    if (updated !== raw) return JSON.parse(updated);
  }
  throw new Error("Session renewal timed out");
}
