import type { Block, LinksBlock, SummaryBlock, TableBlock, TextBlock } from "./blocks";

export type MessageStatus = "streaming" | "complete" | "stopped" | "error";

export type ToolCallSummary = {
  id: string;
  name: string;
  status: "running" | "success" | "error";
  summary: string;
  duration_ms?: number | null;
};

export type Message = {
  id: string;
  role: "user" | "assistant";
  blocks: Block[];
  status: MessageStatus;
  tool_calls: ToolCallSummary[];
  created_at: string;
};

// A2 GET /chat/messages
export type MessagesPage = {
  conversation_id: string;
  messages: Message[]; // 오래된 → 최신
  next_cursor: string | null;
};

// ---------- F2 프로젝트 ----------
export type Project = {
  id: string;
  name: string;
  instructions: string; // 이 프로젝트에서만 쓰는 지침 (시스템 프롬프트에 붙음)
  archived: boolean;
  conversation_id: string;
  created_at: string;
  updated_at: string;
};
export type ProjectList = { items: Project[] }; // updated_at 최신순
export type ProjectCreate = { name: string; instructions?: string };
export type ProjectUpdate = { name?: string; instructions?: string; archived?: boolean };

export type ApiError = { error: { code: string; message: string } };

// ---------- F3 기억 (A5~A7) ----------
export type MemoryCategory = "profile" | "preference" | "person" | "ongoing";

export type Memory = {
  id: string;
  category: MemoryCategory;
  content: string;
  source: "auto" | "tool" | "manual";
  score: number | null; // q 검색일 때만
  created_at: string;
  updated_at: string;
};

// A5 GET /memories
export type MemoriesPage = {
  items: Memory[];
  counts: Record<MemoryCategory, number>;
  next_cursor: string | null;
};

// A6 PATCH /memories/{id}
export type MemoryUpdate = { content?: string; category?: MemoryCategory };

// ---------- F8 예약 작업 ----------
export type ScheduleType = "once" | "interval" | "daily";
export type TaskStatus = "active" | "paused" | "done";
export type RunStatus = "success" | "error" | "needs_approval";

export type ScheduledTask = {
  id: string;
  name: string;
  prompt: string;
  schedule_type: ScheduleType;
  run_at: string | null;
  interval_minutes: number | null;
  daily_time: string | null; // "HH:MM" (Asia/Seoul)
  status: TaskStatus;
  next_run_at: string | null;
  last_run_at: string | null;
  conversation_id: string;
  project_id: string | null;
  created_at: string;
  updated_at: string;
};
export type TaskList = { items: ScheduledTask[] };
export type TaskRun = {
  id: string;
  task_id: string;
  status: RunStatus;
  started_at: string;
  finished_at: string;
  message_id: string | null;
  summary: string;
};
export type TaskRunList = { items: TaskRun[] }; // 최신순
export type TaskCreate = {
  name: string;
  prompt: string;
  schedule_type: ScheduleType;
  run_at?: string | null;
  interval_minutes?: number | null;
  daily_time?: string | null;
  project_id?: string | null;
};
export type TaskUpdate = { name?: string; prompt?: string; status?: "active" | "paused" };

// ---------- F9 스킬 ----------
export type Skill = {
  id: string;
  name: string;
  description: string; // 언제 쓰는 스킬인지 (비슷한 질문에서 자동으로 불러옴)
  content: string; // 따라야 할 방법
  enabled: boolean;
  score?: number | null;
  created_at: string;
  updated_at: string;
};
export type SkillList = { items: Skill[] };
export type SkillCreate = { name: string; description: string; content: string };
export type SkillUpdate = Partial<SkillCreate> & { enabled?: boolean };

// ---------- F12 페이지 ----------
export type PageSummary = { id: string; title: string; url: string; is_public: boolean; created_at: string; updated_at: string };
export type Page = PageSummary & { html: string }; // 서버가 위험한 태그를 정리한 HTML
export type PageList = { items: PageSummary[] };

// ---------- F11 Home 패널 ----------
export type PanelStatus = "pending" | "ok" | "error"; // pending = 첫 값 기다리는 중
export type Panel = {
  id: string;
  title: string;
  prompt: string; // 갱신 때 에이전트에게 줄 질문
  refresh_minutes: number | null; // null = 자동 갱신 안 함
  blocks: (TextBlock | TableBlock | SummaryBlock | LinksBlock)[]; // 마지막 성공 값
  status: PanelStatus;
  error: string | null; // 마지막 갱신 실패 이유 (blocks는 이전 값 유지)
  last_refreshed_at: string | null;
  next_refresh_at: string | null;
  created_at: string;
  updated_at: string;
};
export type PanelList = { items: Panel[] };
export type PanelCreate = { title: string; prompt: string; refresh_minutes?: number | null };
export type PanelUpdate = Partial<PanelCreate>;
