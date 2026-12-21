import type { Panel, PanelCreate, PanelList, PanelUpdate, Page, PageList, Skill, SkillCreate, SkillList, SkillUpdate, ScheduledTask, TaskCreate, TaskList, TaskRun, TaskRunList, TaskUpdate, ApiError, MemoriesPage, Memory, MemoryCategory, MemoryUpdate, MessagesPage, Project, ProjectCreate, ProjectList, ProjectUpdate } from "@/types/api";

// 비어 있으면 Next 안의 가짜 서버 사용
export const API_URL = process.env.NEXT_PUBLIC_API_URL || "/mock-api";

export class ApiRequestError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
}

export async function toApiError(res: Response): Promise<ApiRequestError> {
  try {
    const body = (await res.json()) as ApiError;
    return new ApiRequestError(res.status, body.error.code, body.error.message);
  } catch {
    return new ApiRequestError(res.status, "INTERNAL_ERROR", "서버 오류가 발생했어요.");
  }
}

// A2 (projectId가 있으면 그 프로젝트의 대화)
export async function getMessages(before?: string | null, limit = 30, projectId?: string | null): Promise<MessagesPage> {
  const qs = new URLSearchParams({ limit: String(limit) });
  if (before) qs.set("before", before);
  if (projectId) qs.set("project_id", projectId);
  const res = await fetch(`${API_URL}/chat/messages?${qs}`);
  if (!res.ok) throw await toApiError(res);
  return res.json();
}

// A4
export async function stopMessage(messageId: string): Promise<void> {
  await fetch(`${API_URL}/chat/stop`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message_id: messageId }),
  });
}

// A5: category 필터, q 의미 검색, before 커서
export async function getMemories(params: { category?: MemoryCategory | null; q?: string; before?: string | null }): Promise<MemoriesPage> {
  const qs = new URLSearchParams({ limit: "50" });
  if (params.category) qs.set("category", params.category);
  if (params.q) qs.set("q", params.q);
  if (params.before) qs.set("before", params.before);
  const res = await fetch(`${API_URL}/memories?${qs}`);
  if (!res.ok) throw await toApiError(res);
  return res.json();
}

// A6
export async function updateMemory(id: string, body: MemoryUpdate): Promise<Memory> {
  const res = await fetch(`${API_URL}/memories/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw await toApiError(res);
  return res.json();
}

// A7
export async function deleteMemory(id: string): Promise<void> {
  const res = await fetch(`${API_URL}/memories/${id}`, { method: "DELETE" });
  if (!res.ok) throw await toApiError(res);
}

// ---------- F2 프로젝트 ----------
async function json<T>(res: Response): Promise<T> {
  if (!res.ok) throw await toApiError(res);
  return res.json();
}

export async function getProjects(includeArchived = false): Promise<ProjectList> {
  return json(await fetch(`${API_URL}/projects?include_archived=${includeArchived}`));
}

export async function getProject(id: string): Promise<Project> {
  return json(await fetch(`${API_URL}/projects/${id}`));
}

export async function createProject(body: ProjectCreate): Promise<Project> {
  return json(await fetch(`${API_URL}/projects`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  }));
}

export async function updateProject(id: string, body: ProjectUpdate): Promise<Project> {
  return json(await fetch(`${API_URL}/projects/${id}`, {
    method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  }));
}

export async function deleteProject(id: string): Promise<void> {
  const res = await fetch(`${API_URL}/projects/${id}`, { method: "DELETE" });
  if (!res.ok) throw await toApiError(res);
}

// ---------- F6 승인 ----------
// 승인/거절 → 이어지는 답변 SSE (Response 그대로 돌려줌: 헤더 X-Message-Id + body 스트림)
export async function decideApproval(id: string, decision: "approve" | "reject", signal?: AbortSignal): Promise<Response> {
  const res = await fetch(`${API_URL}/approvals/${id}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ decision }),
    signal,
  });
  if (!res.ok || !res.body) throw await toApiError(res);
  return res;
}

// ---------- F8 예약 작업 ----------
const JSON_HEADERS = { "Content-Type": "application/json" };

export async function getTasks(): Promise<TaskList> {
  return json(await fetch(`${API_URL}/tasks`));
}

export async function createTask(body: TaskCreate): Promise<ScheduledTask> {
  return json(await fetch(`${API_URL}/tasks`, { method: "POST", headers: JSON_HEADERS, body: JSON.stringify(body) }));
}

export async function updateTask(id: string, body: TaskUpdate): Promise<ScheduledTask> {
  return json(await fetch(`${API_URL}/tasks/${id}`, { method: "PATCH", headers: JSON_HEADERS, body: JSON.stringify(body) }));
}

export async function deleteTask(id: string): Promise<void> {
  const res = await fetch(`${API_URL}/tasks/${id}`, { method: "DELETE" });
  if (!res.ok) throw await toApiError(res);
}

export async function runTaskNow(id: string): Promise<TaskRun> {
  return json(await fetch(`${API_URL}/tasks/${id}/run`, { method: "POST" }));
}

export async function getTaskRuns(id: string): Promise<TaskRunList> {
  return json(await fetch(`${API_URL}/tasks/${id}/runs?limit=20`));
}

// ---------- F9 스킬 ----------
export async function getSkills(): Promise<SkillList> {
  return json(await fetch(`${API_URL}/skills`));
}

export async function createSkill(body: SkillCreate): Promise<Skill> {
  return json(await fetch(`${API_URL}/skills`, { method: "POST", headers: JSON_HEADERS, body: JSON.stringify(body) }));
}

export async function updateSkill(id: string, body: SkillUpdate): Promise<Skill> {
  return json(await fetch(`${API_URL}/skills/${id}`, { method: "PATCH", headers: JSON_HEADERS, body: JSON.stringify(body) }));
}

export async function deleteSkill(id: string): Promise<void> {
  const res = await fetch(`${API_URL}/skills/${id}`, { method: "DELETE" });
  if (!res.ok) await json(res);
}

// ---------- F12 페이지 ----------
export async function getPages(): Promise<PageList> {
  return json(await fetch(`${API_URL}/pages`));
}

export async function getPage(id: string): Promise<Page> {
  return json(await fetch(`${API_URL}/pages/${id}`));
}

export async function setPagePublic(id: string, is_public: boolean): Promise<Page> {
  return json(await fetch(`${API_URL}/pages/${id}`, {
    method: "PATCH", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ is_public }),
  }));
}

export async function deletePage(id: string): Promise<void> {
  const res = await fetch(`${API_URL}/pages/${id}`, { method: "DELETE" });
  if (!res.ok) await json(res);
}

// ---------- F11 Home 패널 ----------
export async function getPanels(): Promise<PanelList> {
  return json(await fetch(`${API_URL}/panels`));
}

export async function createPanel(body: PanelCreate): Promise<Panel> {
  return json(await fetch(`${API_URL}/panels`, { method: "POST", headers: JSON_HEADERS, body: JSON.stringify(body) }));
}

export async function updatePanel(id: string, body: PanelUpdate): Promise<Panel> {
  return json(await fetch(`${API_URL}/panels/${id}`, { method: "PATCH", headers: JSON_HEADERS, body: JSON.stringify(body) }));
}

export async function deletePanel(id: string): Promise<void> {
  const res = await fetch(`${API_URL}/panels/${id}`, { method: "DELETE" });
  if (!res.ok) await json(res);
}

// 지금 갱신: 에이전트 실행이 끝날 때까지 기다렸다가 패널을 돌려준다 (수 초 걸릴 수 있음)
export async function refreshPanel(id: string): Promise<Panel> {
  return json(await fetch(`${API_URL}/panels/${id}/refresh`, { method: "POST" }));
}
