import { errorJson, store } from "@/mocks/store";
import type { Message } from "@/types/api";

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

// POST /approvals/{id} {decision} → 이어지는 답변 SSE
export async function POST(req: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const body = (await req.json().catch(() => ({}))) as { decision?: string };
  if (body.decision !== "approve" && body.decision !== "reject") return errorJson(422, "VALIDATION_ERROR", "decision은 approve 또는 reject예요.");
  const ap = store.approvals[id];
  if (!ap) return errorJson(404, "APPROVAL_NOT_FOUND", "승인 요청을 찾을 수 없어요.");
  if (ap.status !== "pending") return errorJson(409, "APPROVAL_ALREADY_DECIDED", "이미 처리된 요청이에요.");
  if (store.streaming.size > 0) return errorJson(409, "STREAM_IN_PROGRESS", "답변이 끝난 뒤 처리해 주세요.");
  ap.status = body.decision === "approve" ? "approved" : "rejected";
  const orig = ap.thread.find((m) => m.id === ap.messageId);
  orig?.blocks.forEach((b) => { if (b?.type === "approval" && b.approval_id === id) b.status = ap.status as "approved" | "rejected"; });

  const aMsg: Message = { id: crypto.randomUUID(), role: "assistant", blocks: [], status: "streaming", tool_calls: [], created_at: new Date().toISOString() };
  ap.thread.push(aMsg);
  store.streaming.add(aMsg.id);
  const text = ap.status === "approved" ? "메일을 보냈어요. (가짜 발송)" : "알겠어요, 보내지 않았어요.";
  const enc = new TextEncoder();
  const stream = new ReadableStream({
    async start(controller) {
      const send = (e: string, d: unknown) => { try { controller.enqueue(enc.encode(`event: ${e}\ndata: ${JSON.stringify(d)}\n\n`)); } catch {} };
      try {
        if (ap.status === "approved") {
          const tid = crypto.randomUUID();
          aMsg.tool_calls.push({ id: tid, name: "send_email", status: "running", summary: ap.summary });
          send("tool_start", { id: tid, name: "send_email", input_summary: ap.summary });
          await sleep(600);
          aMsg.tool_calls = aMsg.tool_calls.map((t) => ({ ...t, status: "success", summary: "발송 완료(가짜)" }));
          send("tool_result", { id: tid, status: "success", summary: "발송 완료(가짜)" });
        }
        aMsg.blocks[0] = { type: "text", text };
        for (const chunk of text.match(/.{1,3}/gsu) ?? []) { send("text_delta", { block_index: 0, text: chunk }); await sleep(30); }
        aMsg.status = "complete";
        send("done", { message_id: aMsg.id, status: "complete" });
      } finally {
        store.streaming.delete(aMsg.id);
        try { controller.close(); } catch {}
      }
    },
  });
  return new Response(stream, { headers: { "Content-Type": "text/event-stream", "Cache-Control": "no-cache", "X-Message-Id": aMsg.id } });
}
