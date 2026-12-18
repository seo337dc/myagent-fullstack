import { pageNotFound, pageStore } from "@/mocks/store";

type Ctx = { params: Promise<{ id: string }> };

// F12 GET /pages/{id} (가짜)
export async function GET(_req: Request, { params }: Ctx) {
  const { id } = await params;
  const p = pageStore.pages.find((x) => x.id === id);
  return p ? Response.json(p) : pageNotFound();
}

// F12 DELETE /pages/{id}
export async function DELETE(_req: Request, { params }: Ctx) {
  const { id } = await params;
  const i = pageStore.pages.findIndex((x) => x.id === id);
  if (i < 0) return pageNotFound();
  pageStore.pages.splice(i, 1);
  return new Response(null, { status: 204 });
}
