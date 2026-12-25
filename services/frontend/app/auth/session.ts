import { createHash, randomBytes } from "node:crypto";
import { redis } from "./redis";
import { renew, type Session } from "./token";
import { cookies } from "next/headers";
import * as oidc from "openid-client";

export const origin = process.env.APP_URL || "http://127.0.0.1:3000";
export const callback = origin + "/auth/callback";
const publicUrl = process.env.KEYCLOAK_URL || "http://127.0.0.1:8080";
const internalUrl = process.env.KEYCLOAK_INTERNAL_URL || publicUrl;
const issuer = publicUrl + "/realms/prompt-manager";
const endpoint = issuer + "/protocol/openid-connect";
const backchannel = internalUrl + "/realms/prompt-manager/protocol/openid-connect";
export const client = new oidc.Configuration({
  issuer,
  authorization_endpoint: endpoint + "/auth",
  token_endpoint: backchannel + "/token",
  jwks_uri: backchannel + "/certs",
  end_session_endpoint: endpoint + "/logout",
}, "prompt-web", undefined, oidc.None());
if (internalUrl.startsWith("http://")) oidc.allowInsecureRequests(client);
oidc.enableNonRepudiationChecks(client);
client.timeout = 5;

type Values = {
  login: { pkceCodeVerifier: string; expectedState: string; expectedNonce: string };
  session: Session;
};

const secure = origin.startsWith("https://");
const prefix = secure ? "__Host-prompt-" : "prompt-";

function key(kind: keyof Values, id: string) {
  return `prompt:${kind}:${createHash("sha256").update(id).digest("hex")}`;
}

export async function save<K extends keyof Values>(kind: K, value: Values[K], seconds: number) {
  const jar = await cookies();
  const name = prefix + kind;
  const previous = jar.get(name)?.value;
  const id = randomBytes(32).toString("base64url");
  const transaction = (await redis()).multi();
  if (previous) transaction.del(key(kind, previous));
  await transaction.set(key(kind, id), JSON.stringify(value), { EX: seconds }).exec();
  jar.set(name, id, { httpOnly: true, sameSite: "lax", secure, path: "/", maxAge: seconds });
}

export async function consume<K extends keyof Values>(kind: K): Promise<Values[K] | undefined> {
  const jar = await cookies();
  const name = prefix + kind;
  const id = jar.get(name)?.value;
  if (!id) return;
  const raw = await (await redis()).getDel(key(kind, id));
  jar.delete(name);
  return raw ? JSON.parse(raw) : undefined;
}

export async function getSession() {
  const id = (await cookies()).get(prefix + "session")?.value;
  if (!id) return;
  const store = await redis();
  const sessionKey = key("session", id);
  const raw = await store.get(sessionKey);
  if (raw) return renew(store, sessionKey, raw, client);
}
