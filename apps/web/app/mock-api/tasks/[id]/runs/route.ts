import { taskNotFound, taskStore } from "@/mocks/store";

export async function GET(_: Request, { params }: { params: Promise<{ id: string }> }) {
  const id = (await params).id;
  if (!taskStore.tasks.some((x) => x.id === id)) return taskNotFound();
  return Response.json({ items: (taskStore.runs[id] ?? []).slice(0, 20) });
}
