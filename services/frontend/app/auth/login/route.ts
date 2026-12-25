import type { NextRequest } from "next/server";
import { redirect } from "next/navigation";
import * as oidc from "openid-client";
import { callback, client, origin, save } from "../session";

export async function GET(request: NextRequest) {
  const signup = request.nextUrl.searchParams.get("signup") === "1";
  // The browser must set the PKCE cookie on the same host as the callback.
  if (request.headers.get("host") !== new URL(origin).host) {
    redirect(new URL(signup ? "/auth/login?signup=1" : "/auth/login", origin).href);
  }

  const pkceCodeVerifier = oidc.randomPKCECodeVerifier();
  const expectedState = oidc.randomState();
  const expectedNonce = oidc.randomNonce();
  await save("login", { pkceCodeVerifier, expectedState, expectedNonce }, 300);
  redirect(oidc.buildAuthorizationUrl(client, {
    redirect_uri: callback,
    scope: "openid profile",
    ...(signup ? { prompt: "create" } : {}),
    response_type: "code",
    state: expectedState,
    nonce: expectedNonce,
    code_challenge_method: "S256",
    code_challenge: await oidc.calculatePKCECodeChallenge(pkceCodeVerifier),
  }).href);
}
