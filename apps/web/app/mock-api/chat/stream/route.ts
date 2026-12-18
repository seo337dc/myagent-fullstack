import { errorJson, projectNotFound, store, threadOf } from "@/mocks/store";
import { pickScenario } from "@/mocks/scenarios";
import type { Message } from "@/types/api";
import type { Block } from "@/types/blocks";

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

// A3 POST /chat/stream {text, client_id} → SSE
export async function POST(req: Request) {
  const body = (await req.json().catch(() => ({}))) as { text?: string; project_id?: string };
  const text = (body.text ?? "").trim();
  if (!text) return errorJson(400, "MESSAGE_EMPTY", "메시지를 입력해 주세요.");
  if (text.length > 8000) return errorJson(400, "MESSAGE_TOO_LONG", "8,000자까지 보낼 수 있어요.");
  const thread = threadOf(body.project_id);
  if (!thread) return projectNotFound();
  const project = store.projects.find((p) => p.id === body.project_id);
  if (project?.archived) return errorJson(409, "PROJECT_ARCHIVED", "보관된 프로젝트예요. 보관을 해제한 뒤 보내 주세요.");
  if (project) project.updated_at = new Date().toISOString(); // 사이드바 최근순
  if (store.streaming.size > 0) return errorJson(409, "STREAM_IN_PROGRESS", "답변이 끝난 뒤 보내 주세요.");

  const now = new Date().toISOString();
  const userMsg: Message = { id: crypto.randomUUID(), role: "user", blocks: [{ type: "text", text }], status: "complete", tool_calls: [], created_at: now };
  const aMsg: Message = { id: crypto.randomUUID(), role: "assistant", blocks: [], status: "streaming", tool_calls: [], created_at: now };
  thread.push(userMsg, aMsg);
  store.streaming.add(aMsg.id);

  const enc = new TextEncoder();
  const stream = new ReadableStream({
    async start(controller) {
      const send = (event: string, data: unknown) => {
        try {
          controller.enqueue(enc.encode(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`));
        } catch {
          store.stopped.add(aMsg.id); // 클라이언트가 연결 끊음 → stop과 같게 처리
        }
      };
      const stopped = () => store.stopped.has(aMsg.id);
      let blockIndex = 0;

      try {
        controller.enqueue(enc.encode(": ping\n\n"));
        for (const step of pickScenario(text)) {
          if (stopped()) break;
          if (step.kind === "tool") {
            const id = crypto.randomUUID();
            aMsg.tool_calls.push({ id, name: step.name, status: "running", summary: step.input });
            send("tool_start", { id, name: step.name, input_summary: step.input });
            await sleep(step.ms);
            const status = step.fail ? "error" : "success";
            aMsg.tool_calls = aMsg.tool_calls.map((t) => (t.id === id ? { ...t, status, summary: step.result, duration_ms: step.ms } : t));
            send("tool_result", { id, status, summary: step.result });
          } else if (step.kind === "text") {
            const idx = blockIndex++;
            aMsg.blocks[idx] = { type: "text", text: "" };
            for (const chunk of step.text.match(/.{1,3}/gsu) ?? []) {
              if (stopped()) break;
              (aMsg.blocks[idx] as Extract<Block, { type: "text" }>).text += chunk;
              send("text_delta", { block_index: idx, text: chunk });
              await sleep(40);
            }
          } else if (step.kind === "block") {
            await sleep(200);
            const idx = blockIndex++;
            aMsg.blocks[idx] = step.block;
            send("block", { block_index: idx, block: step.block });
          } else if (step.kind === "approval") {
            await sleep(200);
            const idx = blockIndex++;
            const approvalId = crypto.randomUUID();
            const block = { type: "approval" as const, approval_id: approvalId, tool: step.tool, summary: step.summary, details: step.details, status: "pending" as const };
            aMsg.blocks[idx] = block;
            store.approvals[approvalId] = { messageId: aMsg.id, thread, summary: step.summary, status: "pending" };
            send("approval_request", { block_index: idx, block });
            break; // 여기서 멈추고 정상 종료(done). 재개는 POST /approvals/{id}
          } else if (step.kind === "error") {
            aMsg.status = "error";
            send("error", { code: step.code, message: step.message, retryable: true });
            return;
          }
        }
        aMsg.status = stopped() ? "stopped" : "complete";
        send("done", { message_id: aMsg.id, status: aMsg.status === "stopped" ? "stopped" : "complete" });
      } finally {
        store.streaming.delete(aMsg.id);
        store.stopped.delete(aMsg.id);
        try { controller.close(); } catch {}
      }
    },
  });

  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache",
      "X-User-Message-Id": userMsg.id,
      "X-Message-Id": aMsg.id,
    },
  });
}
