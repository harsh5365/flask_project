import GlobalSearch from "./prompts/global-search";
import { ThemeToggle } from "./theme-toggle";
import { Brand } from "./shell-brand";
import { LogOut } from "lucide-react";
import { redirect } from "next/navigation";
import { buildEndSessionUrl } from "openid-client";
import { client, lookup, origin } from "./auth/session";

async function logout() {
  "use server";
  await lookup("session", true);
  await lookup("login", true);
  redirect(buildEndSessionUrl(client, { post_logout_redirect_uri: origin + "/" }).href);
}

export async function Header({ query }: { query?: string }) {
  const session = await lookup("session");
  if (!session) redirect("/");
  return (
    <header className="top">
      <Brand />
      {query !== undefined && (
        <>
          <a className="explore-link" href="/prompts?view=explore">Explore</a>
          <GlobalSearch initialQuery={query} />
        </>
      )}
      <form action={logout} className="account">
        <span>{session.name}</span>
        <ThemeToggle />
        <button className="quiet" aria-label="Sign out" title="Sign out">
          <LogOut />
        </button>
      </form>
    </header>
  );
}
