import { pageStore } from "@/mocks/store";

// F12 GET /pages (가짜): HTML 제외 목록, 최신 먼저
export async function GET() {
  await new Promise((r) => setTimeout(r, 150));
  const items = [...pageStore.pages]
    .sort((a, b) => b.created_at.localeCompare(a.created_at))
    .map(({ html: _html, ...rest }) => rest);
  return Response.json({ items });
}
