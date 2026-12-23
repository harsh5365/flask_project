import { workspaceRole } from "./request";
import { redirect } from "next/navigation";
import { Header } from "./shell";
import Welcome from "./welcome";
import { lookup } from "./auth/session";

export const dynamic = "force-dynamic";

export default async function Home({ searchParams }: PageProps<"/">) {
  const session = await lookup("session");
  const params = await searchParams;
  if (!session) return <Welcome failed={params.login === "failed"} />;
  const role = await workspaceRole();
  if (!role) {
    return (
      <>
        <Header />
        <main className="panel">
          <h1>Application access required</h1>
        </main>
      </>
    );
  }
  redirect(role === "admin" ? "/admin" : "/prompts");
}
