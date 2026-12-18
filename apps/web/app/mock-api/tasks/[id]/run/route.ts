import { taskNotFound, taskStore } from "@/mocks/store";
import type { TaskRun } from "@/types/api";

// F8 POST /tasks/{id}/run: 지금 실행 (가짜: 바로 성공 기록)
export async function POST(_: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const t = taskStore.tasks.find((x) => x.id === id);
  if (!t) return taskNotFound();
  const now = new Date().toISOString();
  const run: TaskRun = { id: crypto.randomUUID(), task_id: t.id, status: "success", started_at: now, finished_at: now, message_id: null, summary: `'${t.name}' 실행 결과 (가짜 응답)` };
  (taskStore.runs[t.id] ??= []).unshift(run);
  t.last_run_at = now;
  if (t.schedule_type === "once") { t.status = "done"; t.next_run_at = null; }
  return Response.json(run);
}
