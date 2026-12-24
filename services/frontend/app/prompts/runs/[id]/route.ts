import { request } from "../../../request";

export async function GET(_: Request, context: RouteContext<"/prompts/runs/[id]">) {
  const { id } = await context.params;
  if (!/^[a-f0-9-]{36}$/.test(id)) return new Response(null, { status: 404 });
  const result = await request("/runs/" + id + "/stream", { signal: _.signal });
  return new Response(result.body, {
    status: result.status,
    headers: { "Content-Type": "text/event-stream", "Cache-Control": "private, no-store" },
  });
}
