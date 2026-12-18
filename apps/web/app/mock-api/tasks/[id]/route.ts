import { errorJson, taskNotFound, taskStore } from "@/mocks/store";

type Ctx = { params: Promise<{ id: string }> };

export async function GET(_: Request, { params }: Ctx) {
  const { id } = await params;
  const t = taskStore.tasks.find((x) => x.id === id);
  return t ? Response.json(t) : taskNotFound();
}

// F8 PATCH {name?, prompt?, status?: active|paused}
export async function PATCH(req: Request, { params }: Ctx) {
  const { id } = await params;
  const t = taskStore.tasks.find((x) => x.id === id);
  if (!t) return taskNotFound();
  const b = (await req.json().catch(() => ({}))) as { name?: string; prompt?: string; status?: string };
  if (b.name !== undefined) {
    const n = b.name.trim();
    if (!n || n.length > 60) return errorJson(422, "VALIDATION_ERROR", "이름은 1~60자로 입력해 주세요.");
    t.name = n;
  }
  if (b.prompt !== undefined) {
    if (!b.prompt.trim()) return errorJson(422, "VALIDATION_ERROR", "할 일은 비워 둘 수 없어요.");
    t.prompt = b.prompt.trim();
  }
  if (b.status === "active" || b.status === "paused") {
    if (t.status === "done") return errorJson(409, "TASK_DONE", "이미 끝난 작업이에요.");
    t.status = b.status;
  }
  t.updated_at = new Date().toISOString();
  return Response.json(t);
}

export async function DELETE(_: Request, { params }: Ctx) {
  const { id } = await params;
  const i = taskStore.tasks.findIndex((x) => x.id === id);
  if (i === -1) return taskNotFound();
  taskStore.tasks.splice(i, 1);
  delete taskStore.runs[id];
  return new Response(null, { status: 204 });
}
