import { request } from "../../request";
import { libraryItem, type Prompt } from "../types";

export async function GET(req: Request) {
  const params = new URL(req.url).searchParams;
  const query = new URLSearchParams({
    q: params.get("q") ?? "",
    include_mine: "true",
  });
  const response = await request(`/prompts/explore?${query}`);
  if (!response.ok) return new Response(null, { status: response.status });
  const prompts: Prompt[] = await response.json();
  return Response.json(prompts.map(libraryItem), { headers: { "Cache-Control": "no-store" } });
}
