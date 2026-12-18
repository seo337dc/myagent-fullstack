import { errorJson, store } from "@/mocks/store";
import type { Project } from "@/types/api";

// F2 GET /projects?include_archived= (가짜): 최근 대화순
export async function GET(req: Request) {
  const all = new URL(req.url).searchParams.get("include_archived") === "true";
  const items = store.projects.filter((p) => all || !p.archived).sort((a, b) => b.updated_at.localeCompare(a.updated_at));
  await new Promise((r) => setTimeout(r, 150));
  return Response.json({ items });
}

// F2 POST /projects {name, instructions?}
export async function POST(req: Request) {
  const body = (await req.json().catch(() => ({}))) as { name?: string; instructions?: string };
  const name = (body.name ?? "").trim();
  if (!name || name.length > 60) return errorJson(422, "VALIDATION_ERROR", "이름은 1~60자로 입력해 주세요.");
  if ((body.instructions ?? "").length > 4000) return errorJson(422, "VALIDATION_ERROR", "지침은 4,000자까지예요.");
  const now = new Date().toISOString();
  const p: Project = {
    id: crypto.randomUUID(), name, instructions: (body.instructions ?? "").trim(), archived: false,
    conversation_id: crypto.randomUUID(), created_at: now, updated_at: now,
  };
  store.projects.push(p);
  store.threads[p.id] = [];
  return Response.json(p, { status: 201 });
}
