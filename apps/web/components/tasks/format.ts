import type { RunStatus, ScheduledTask, TaskStatus } from "@/types/api";

export const STATUS_LABEL: Record<TaskStatus, string> = { active: "실행 중", paused: "일시정지", done: "끝남" };
export const RUN_LABEL: Record<RunStatus, string> = { success: "성공", error: "실패", needs_approval: "승인 필요" };

// 사람이 읽는 스케줄 설명
export function scheduleText(t: ScheduledTask): string {
  if (t.schedule_type === "daily") return `매일 ${t.daily_time}`;
  if (t.schedule_type === "interval") {
    const m = t.interval_minutes ?? 0;
    return m % 60 === 0 ? `${m / 60}시간마다` : `${m}분마다`;
  }
  return `한 번 · ${fmt(t.run_at)}`;
}

export function fmt(iso: string | null): string {
  if (!iso) return "-";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "-";
  return d.toLocaleString("ko-KR", { timeZone: "Asia/Seoul", month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit", hour12: false });
}
