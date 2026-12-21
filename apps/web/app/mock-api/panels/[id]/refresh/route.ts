import { fakeRefresh, panelNotFound, panelStore } from "@/mocks/store";

type Ctx = { params: Promise<{ id: string }> };

// F11 POST /panels/{id}/refresh (가짜): 1초 "에이전트 실행" 뒤 값 갱신
export async function POST(_req: Request, { params }: Ctx) {
  const { id } = await params;
  const p = panelStore.panels.find((x) => x.id === id);
  if (!p) return panelNotFound();
  await new Promise((r) => setTimeout(r, 1000));
  return Response.json(fakeRefresh(p));
}
