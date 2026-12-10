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
