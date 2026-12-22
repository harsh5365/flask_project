import { randomBytes } from "node:crypto";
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

// Single Next.js process. A restart expires all pending logins and sessions.
type Values = {
  login: { pkceCodeVerifier: string; expectedState: string; expectedNonce: string };
  session: { access: string; name: string };
};
type Stores = {
  [K in keyof Values]: Map<string, { value: Values[K]; expires: number }>;
};

declare global {
  var promptSessions: Stores | undefined;
}

const stores: Stores = globalThis.promptSessions ??= {
  login: new Map(),
  session: new Map(),
};
const secure = origin.startsWith("https://");
const prefix = secure ? "__Host-prompt-" : "prompt-";

export async function save<K extends keyof Values>(kind: K, value: Values[K], seconds: number) {
  const entries = stores[kind];
  const jar = await cookies();
  const name = prefix + kind;
  const previous = jar.get(name)?.value;
  if (previous) entries.delete(previous);
  const id = randomBytes(32).toString("base64url");
  entries.set(id, { value, expires: Date.now() + seconds * 1000 });
  setTimeout(() => entries.delete(id), seconds * 1000).unref();
  jar.set(name, id, { httpOnly: true, sameSite: "lax", secure, path: "/", maxAge: seconds });
}

export async function lookup<K extends keyof Values>(
  kind: K, consume = false,
): Promise<Values[K] | undefined> {
  const entries = stores[kind];
  const jar = await cookies();
  const name = prefix + kind;
  const id = jar.get(name)?.value;
  if (!id) return;
  const entry = entries.get(id);
  if (consume) {
    jar.delete(name);
    entries.delete(id);
  }
  if (entry && entry.expires > Date.now()) return entry.value;
}
