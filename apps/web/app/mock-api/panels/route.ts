import { errorJson, fakeRefresh, panelStore } from "@/mocks/store";
import type { Panel, PanelCreate } from "@/types/api";

// F11 GET /panels (가짜): 만든 순서. 시각이 된 패널은 여기서 갱신(서버 스케줄러 흉내)
export async function GET() {
  await new Promise((r) => setTimeout(r, 150));
  const now = Date.now();
  for (const p of panelStore.panels) {
    if (p.next_refresh_at && new Date(p.next_refresh_at).getTime() <= now) fakeRefresh(p);
  }
  return Response.json({ items: panelStore.panels });
}

// F11 POST /panels
export async function POST(req: Request) {
  const body = (await req.json()) as PanelCreate;
  const title = body.title?.trim();
  const prompt = body.prompt?.trim();
  const every = body.refresh_minutes === undefined ? 60 : body.refresh_minutes;
  if (!title || !prompt || (every !== null && (every < 15 || every > 1440))) {
    return errorJson(422, "VALIDATION_ERROR", "제목·질문을 채우고, 갱신 주기는 15~1440분이어야 해요.");
  }
  if (panelStore.panels.length >= 12) return errorJson(409, "PANEL_LIMIT", "패널은 12개까지 만들 수 있어요.");
  const now = new Date();
  const p: Panel = {
    id: crypto.randomUUID(), title, prompt, refresh_minutes: every, blocks: [], status: "pending", error: null,
    last_refreshed_at: null, next_refresh_at: new Date(now.getTime() + 3_000).toISOString(), // 3초 뒤 첫 값
    created_at: now.toISOString(), updated_at: now.toISOString(),
  };
  panelStore.panels.push(p);
  return Response.json(p, { status: 201 });
}
