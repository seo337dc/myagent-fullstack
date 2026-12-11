import { memories } from "@/mocks/memoryStore";

type Ctx = { params: Promise<{ id: string }> };
const notFound = () => Response.json({ error: { code: "NOT_FOUND", message: "기억을 찾을 수 없어요." } }, { status: 404 });

// A6 (가짜)
export async function PATCH(req: Request, { params }: Ctx) {
  const { id } = await params;
  const m = memories.find((x) => x.id === id);
  if (!m) return notFound();
  const body = await req.json();
  if (body.content !== undefined && !String(body.content).trim())
    return Response.json({ error: { code: "VALIDATION_ERROR", message: "빈 내용은 저장할 수 없어요." } }, { status: 422 });
  if (body.content) m.content = String(body.content).trim();
  if (body.category) m.category = body.category;
  m.source = "manual";
  m.updated_at = new Date().toISOString();
  return Response.json(m);
}

// A7 (가짜)
export async function DELETE(_: Request, { params }: Ctx) {
  const { id } = await params;
  const i = memories.findIndex((x) => x.id === id);
  if (i === -1) return notFound();
  memories.splice(i, 1);
  return new Response(null, { status: 204 });
}
