import { projectNotFound, store, threadOf } from "@/mocks/store";

// A2 GET /chat/messages?before=&limit=
export async function GET(req: Request) {
  const url = new URL(req.url);
  const limit = Math.min(Math.max(Number(url.searchParams.get("limit") ?? 30), 1), 50);
  const before = url.searchParams.get("before");

  const projectId = url.searchParams.get("project_id");
  const all = threadOf(projectId); // 오래된 → 최신
  if (!all) return projectNotFound();
  let end = all.length;
  if (before) {
    const [, id] = Buffer.from(before, "base64").toString().split("|");
    const idx = all.findIndex((m) => m.id === id);
    end = idx === -1 ? 0 : idx;
  }
  const start = Math.max(0, end - limit);
  const page = all.slice(start, end);
  const first = page[0];
  const next_cursor = start > 0 && first ? Buffer.from(`${first.created_at}|${first.id}`).toString("base64") : null;

  await new Promise((r) => setTimeout(r, 300));
  return Response.json({ conversation_id: projectId ? store.projects.find((p) => p.id === projectId)!.conversation_id : store.conversationId, messages: page, next_cursor });
}
