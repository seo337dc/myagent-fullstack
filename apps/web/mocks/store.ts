// 가짜 서버 메모리 저장소 (FastAPI 붙이면 삭제). 서버 재시작 시 초기화.
import type { Message, Project } from "@/types/api";

type Store = {
  conversationId: string;
  messages: Message[]; // 메인 대화
  projects: Project[]; // F2
  threads: Record<string, Message[]>; // 프로젝트 id → 그 프로젝트의 대화
  approvals: Record<string, { messageId: string; thread: Message[]; summary: string; status: "pending" | "approved" | "rejected" | "expired" }>; // F6
  streaming: Set<string>;
  stopped: Set<string>;
};

const g = globalThis as unknown as { __mockStore?: Store };

function seed(): Message[] {
  const base = Date.now() - 1000 * 60 * 60;
  const msgs: Message[] = [];
  // 페이지네이션 확인용 과거 메시지 34개
  for (let i = 0; i < 17; i++) {
    const t = new Date(base + i * 60_000).toISOString();
    msgs.push({ id: crypto.randomUUID(), role: "user", blocks: [{ type: "text", text: `예전 질문 ${i + 1}` }], status: "complete", tool_calls: [], created_at: t });
    msgs.push({ id: crypto.randomUUID(), role: "assistant", blocks: [{ type: "text", text: `예전 답변 ${i + 1}이에요.` }], status: "complete", tool_calls: [], created_at: t });
  }
  return msgs;
}

export const store: Store = (g.__mockStore ??= {
  conversationId: crypto.randomUUID(),
  messages: seed(),
  projects: [],
  threads: {},
  approvals: {},
  streaming: new Set(),
  stopped: new Set(),
});

export const errorJson = (status: number, code: string, message: string) =>
  Response.json({ error: { code, message } }, { status });

// F2: project_id → 그 대화의 메시지 배열 (없으면 메인). 모르는 프로젝트면 null
export function threadOf(projectId: string | null | undefined): Message[] | null {
  if (!projectId) return store.messages;
  return store.projects.some((p) => p.id === projectId) ? (store.threads[projectId] ??= []) : null;
}

export const projectNotFound = () => errorJson(404, "PROJECT_NOT_FOUND", "프로젝트를 찾을 수 없어요.");

// ---------- F8 예약 작업 (가짜) ----------
import type { ScheduledTask, TaskRun } from "@/types/api";
type TaskStore = { tasks: ScheduledTask[]; runs: Record<string, TaskRun[]> };
const tg = globalThis as unknown as { __mockTasks?: TaskStore };
export const taskStore: TaskStore = (tg.__mockTasks ??= { tasks: [], runs: {} });
export const taskNotFound = () => errorJson(404, "TASK_NOT_FOUND", "예약 작업을 찾을 수 없어요.");

// F9 스킬 (가짜 서버 메모리)
import type { Skill } from "@/types/api";
const sg = globalThis as unknown as { __mockSkills?: { skills: Skill[] } };
export const skillStore: { skills: Skill[] } = (sg.__mockSkills ??= { skills: [] });
export const skillNotFound = () => errorJson(404, "NOT_FOUND", "스킬을 찾을 수 없어요.");

// F12 페이지 (가짜 서버 메모리)
import type { Page } from "@/types/api";
const pg = globalThis as unknown as { __mockPages?: { pages: Page[] } };
export const pageStore: { pages: Page[] } = (pg.__mockPages ??= { pages: [] });
export const pageNotFound = () => errorJson(404, "NOT_FOUND", "페이지를 찾을 수 없어요.");

// F11 Home 패널 (가짜 서버 메모리). 가짜 "에이전트": 질문과 현재 시각으로 값을 만든다
import type { Panel } from "@/types/api";
const pn = globalThis as unknown as { __mockPanels?: { panels: Panel[] } };
export const panelStore: { panels: Panel[] } = (pn.__mockPanels ??= { panels: [] });
export const panelNotFound = () => errorJson(404, "PANEL_NOT_FOUND", "패널을 찾을 수 없어요.");
export function fakeRefresh(p: Panel): Panel {
  const now = new Date();
  const time = now.toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" });
  p.blocks = p.prompt.includes("날씨")
    ? [
        { type: "text", text: `지금(${time}) 맑음, 4°C예요. (가짜 값)` },
        { type: "table", title: "오늘", columns: ["시간", "기온"], rows: [["오후 3시", "6°"], ["오후 6시", "3°"]] },
      ]
    : [{ type: "text", text: `“${p.prompt}” 가짜 값 · ${time} 기준` }];
  p.status = "ok";
  p.error = null;
  p.last_refreshed_at = now.toISOString();
  p.next_refresh_at = p.refresh_minutes ? new Date(now.getTime() + p.refresh_minutes * 60_000).toISOString() : null;
  p.updated_at = now.toISOString();
  return p;
}
