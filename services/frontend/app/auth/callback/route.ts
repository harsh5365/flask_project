import { redirect } from "next/navigation";
import * as oidc from "openid-client";
import { callback, client, lookup, save } from "../session";

export async function GET(request: Request) {
  const checks = await lookup("login", true);
  if (!checks) redirect("/?login=failed");
  const url = new URL(callback);
  url.search = new URL(request.url).search;
  try {
    const tokens = await oidc.authorizationCodeGrant(client, url, checks);
    const claims = tokens.claims();
    if (!claims || !tokens.expires_in) throw new Error("Missing identity or token lifetime");
    await save("session", {
      access: tokens.access_token,
      name: typeof claims.preferred_username === "string" ? claims.preferred_username : claims.sub,
    }, tokens.expires_in);
  } catch (error) {
    console.warn("Keycloak sign-in failed", error instanceof Error ? error.name : "Unknown error");
    redirect("/?login=failed");
  }
  redirect("/");
}
