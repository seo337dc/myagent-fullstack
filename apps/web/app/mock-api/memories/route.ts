import { counts, memories } from "@/mocks/memoryStore";

// A5 (가짜): q는 글자 포함 여부로 흉내 (실제 서버는 임베딩 의미 검색)
export async function GET(req: Request) {
  const url = new URL(req.url);
  const category = url.searchParams.get("category");
  const q = url.searchParams.get("q")?.trim();
  let items = [...memories].sort((a, b) => b.created_at.localeCompare(a.created_at));
  if (category) items = items.filter((m) => m.category === category);
  if (q) {
    const words = q.split(/\s+/);
    items = items
      .map((m) => ({ ...m, score: words.filter((w) => m.content.includes(w)).length / words.length }))
      .filter((m) => (m.score ?? 0) > 0)
      .sort((a, b) => (b.score ?? 0) - (a.score ?? 0));
  }
  await new Promise((r) => setTimeout(r, 200));
  return Response.json({ items, counts: counts(), next_cursor: null });
}
