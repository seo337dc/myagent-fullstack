// 가짜 서버 메모리 저장소 (FastAPI 붙이면 삭제). 서버 재시작 시 초기화.
import type { Message } from "@/types/api";

type Store = { conversationId: string; messages: Message[]; streaming: Set<string>; stopped: Set<string> };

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
  streaming: new Set(),
  stopped: new Set(),
});

export const errorJson = (status: number, code: string, message: string) =>
  Response.json({ error: { code, message } }, { status });
