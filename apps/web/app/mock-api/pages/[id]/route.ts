import { pageNotFound, pageStore } from "@/mocks/store";

type Ctx = { params: Promise<{ id: string }> };

// F12 GET /pages/{id} (가짜)
export async function GET(_req: Request, { params }: Ctx) {
  const { id } = await params;
  const p = pageStore.pages.find((x) => x.id === id);
  return p ? Response.json(p) : pageNotFound();
}

// F12 PATCH /pages/{id} {is_public} (가짜)
export async function PATCH(req: Request, { params }: Ctx) {
  const { id } = await params;
  const p = pageStore.pages.find((x) => x.id === id);
  if (!p) return pageNotFound();
  const body = await req.json().catch(() => ({}));
  if (typeof body.is_public !== "boolean") return Response.json({ code: "VALIDATION_ERROR", message: "is_public 이 필요해요." }, { status: 422 });
  p.is_public = body.is_public;
  p.updated_at = new Date().toISOString();
  return Response.json(p);
}

// F12 DELETE /pages/{id}
export async function DELETE(_req: Request, { params }: Ctx) {
  const { id } = await params;
  const i = pageStore.pages.findIndex((x) => x.id === id);
  if (i < 0) return pageNotFound();
  pageStore.pages.splice(i, 1);
  return new Response(null, { status: 204 });
}
