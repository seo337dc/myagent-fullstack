import { errorJson, store, taskStore } from "@/mocks/store";
import type { ScheduledTask, TaskCreate } from "@/types/api";

// F8 GET /tasks (가짜)
export async function GET() {
  await new Promise((r) => setTimeout(r, 150));
  return Response.json({ items: [...taskStore.tasks].sort((a, b) => b.created_at.localeCompare(a.created_at)) });
}

// F8 POST /tasks: 스케줄 종류별 필수값 검증
export async function POST(req: Request) {
  const b = (await req.json().catch(() => ({}))) as Partial<TaskCreate>;
  const name = (b.name ?? "").trim();
  const prompt = (b.prompt ?? "").trim();
  if (!name || name.length > 60 || !prompt) return errorJson(422, "VALIDATION_ERROR", "이름(60자 이내)과 할 일을 입력해 주세요.");
  if (b.schedule_type === "once" && !b.run_at) return errorJson(422, "VALIDATION_ERROR", "실행할 시각을 정해 주세요.");
  if (b.schedule_type === "interval" && !b.interval_minutes) return errorJson(422, "VALIDATION_ERROR", "간격(분)을 입력해 주세요.");
  if (b.schedule_type === "daily" && !/^([01]\d|2[0-3]):[0-5]\d$/.test(b.daily_time ?? "")) return errorJson(422, "VALIDATION_ERROR", "시각을 HH:MM으로 입력해 주세요.");
  if (!b.schedule_type) return errorJson(422, "VALIDATION_ERROR", "반복 방식을 골라 주세요.");
  const now = new Date();
  let next: Date | null = null;
  if (b.schedule_type === "once") next = new Date(b.run_at!);
  else if (b.schedule_type === "interval") next = new Date(now.getTime() + b.interval_minutes! * 60_000);
  else {
    const [h, m] = b.daily_time!.split(":").map(Number);
    next = new Date(now);
    next.setUTCHours(h - 9, m, 0, 0); // 서울 = UTC+9
    if (next <= now) next.setUTCDate(next.getUTCDate() + 1);
  }
  const t: ScheduledTask = {
    id: crypto.randomUUID(), name, prompt, schedule_type: b.schedule_type,
    run_at: b.run_at ?? null, interval_minutes: b.interval_minutes ?? null, daily_time: b.daily_time ?? null,
    status: "active", next_run_at: next.toISOString(), last_run_at: null,
    conversation_id: store.conversationId, project_id: b.project_id ?? null,
    created_at: now.toISOString(), updated_at: now.toISOString(),
  };
  taskStore.tasks.push(t);
  taskStore.runs[t.id] = [];
  return Response.json(t, { status: 201 });
}
