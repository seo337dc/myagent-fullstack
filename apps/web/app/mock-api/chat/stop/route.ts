import { errorJson, store } from "@/mocks/store";

// A4 POST /chat/stop {message_id}
export async function POST(req: Request) {
  const { message_id } = (await req.json()) as { message_id?: string };
  if (!message_id) return errorJson(422, "VALIDATION_ERROR", "message_id가 필요해요.");
  if (store.streaming.has(message_id)) {
    store.stopped.add(message_id);
    return Response.json({ message_id, status: "stopped" }, { status: 202 });
  }
  const msg = [store.messages, ...Object.values(store.threads)].flat().find((m) => m.id === message_id);
  if (!msg) return errorJson(404, "NOT_FOUND", "메시지를 찾을 수 없어요.");
  return Response.json({ message_id, status: msg.status });
}
