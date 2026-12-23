import { request } from "../../request";
import type { Discovery } from "../types";

export async function GET(req: Request) {
  const params = new URL(req.url).searchParams;
  const query = new URLSearchParams({
    q: params.get("q") ?? "",
    rank: "relevance",
    suggest: "true",
  });
  const response = await request(`/prompts/discover?${query}`);
  if (!response.ok) return new Response(null, { status: response.status });
  const results: Discovery = await response.json();
  return Response.json(results, { headers: { "Cache-Control": "no-store" } });
}
