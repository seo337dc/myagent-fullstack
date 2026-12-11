import type { Block } from "./blocks";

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
