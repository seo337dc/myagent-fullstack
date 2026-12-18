import { errorJson, projectNotFound, store } from "@/mocks/store";

type Ctx = { params: Promise<{ id: string }> };

// F2 GET /projects/{id} (가짜)
export async function GET(_: Request, { params }: Ctx) {
  const { id } = await params;
  const p = store.projects.find((x) => x.id === id);
  return p ? Response.json(p) : projectNotFound();
}

// F2 PATCH /projects/{id} {name?, instructions?, archived?}
export async function PATCH(req: Request, { params }: Ctx) {
  const { id } = await params;
  const p = store.projects.find((x) => x.id === id);
  if (!p) return projectNotFound();
  const body = (await req.json().catch(() => ({}))) as { name?: string; instructions?: string; archived?: boolean };
  if (body.name !== undefined) {
    const name = body.name.trim();
    if (!name || name.length > 60) return errorJson(422, "VALIDATION_ERROR", "이름은 1~60자로 입력해 주세요.");
    p.name = name;
  }
  if (body.instructions !== undefined) {
    if (body.instructions.length > 4000) return errorJson(422, "VALIDATION_ERROR", "지침은 4,000자까지예요.");
    p.instructions = body.instructions.trim();
  }
  if (body.archived !== undefined) p.archived = body.archived;
  p.updated_at = new Date().toISOString();
  return Response.json(p);
}

// F2 DELETE /projects/{id}: 대화까지 삭제 (기억은 공통이라 유지)
export async function DELETE(_: Request, { params }: Ctx) {
  const { id } = await params;
  const i = store.projects.findIndex((x) => x.id === id);
  if (i === -1) return projectNotFound();
  store.projects.splice(i, 1);
  delete store.threads[id];
  return new Response(null, { status: 204 });
}
