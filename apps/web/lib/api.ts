import type { ApiError, MemoriesPage, Memory, MemoryCategory, MemoryUpdate, MessagesPage } from "@/types/api";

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

// A2
export async function getMessages(before?: string | null, limit = 30): Promise<MessagesPage> {
  const qs = new URLSearchParams({ limit: String(limit) });
  if (before) qs.set("before", before);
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
