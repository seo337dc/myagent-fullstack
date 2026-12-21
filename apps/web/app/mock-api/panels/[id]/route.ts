import { panelNotFound, panelStore } from "@/mocks/store";
import type { PanelUpdate } from "@/types/api";

type Ctx = { params: Promise<{ id: string }> };

export async function GET(_req: Request, { params }: Ctx) {
  const { id } = await params;
  const p = panelStore.panels.find((x) => x.id === id);
  return p ? Response.json(p) : panelNotFound();
}

// F11 PATCH /panels/{id}: 보낸 필드만 (refresh_minutes: null = 자동 갱신 끄기)
export async function PATCH(req: Request, { params }: Ctx) {
  const { id } = await params;
  const p = panelStore.panels.find((x) => x.id === id);
  if (!p) return panelNotFound();
  const body = (await req.json()) as PanelUpdate;
  if (body.title?.trim()) p.title = body.title.trim();
  if (body.prompt?.trim() && body.prompt.trim() !== p.prompt) {
    p.prompt = body.prompt.trim();
    p.next_refresh_at = new Date().toISOString();
  }
  if ("refresh_minutes" in body) {
    p.refresh_minutes = body.refresh_minutes ?? null;
    const base = p.last_refreshed_at ? new Date(p.last_refreshed_at).getTime() : Date.now();
    if (p.status !== "pending") p.next_refresh_at = p.refresh_minutes ? new Date(base + p.refresh_minutes * 60_000).toISOString() : null;
  }
  p.updated_at = new Date().toISOString();
  return Response.json(p);
}

export async function DELETE(_req: Request, { params }: Ctx) {
  const { id } = await params;
  const i = panelStore.panels.findIndex((x) => x.id === id);
  if (i < 0) return panelNotFound();
  panelStore.panels.splice(i, 1);
  return new Response(null, { status: 204 });
}
