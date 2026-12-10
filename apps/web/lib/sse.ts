import type { ChatEvent } from "@/types/events";

/**
 * fetch 응답 body(ReadableStream)를 SSE 이벤트로 바꾸는 async generator.
 * EventSource는 POST를 못 보내서 직접 파싱한다.
 * 이벤트 구분: 빈 줄(\n\n). ":"로 시작하는 줄은 주석(ping)이라 무시.
 */
export async function* readSSE(body: ReadableStream<Uint8Array>): AsyncGenerator<ChatEvent> {
  const reader = body.getReader();
  const decoder = new TextDecoder(); // 한글이 청크 경계에서 잘려도 stream:true로 이어 붙임
  let buffer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    let sep: number;
    while ((sep = buffer.indexOf("\n\n")) !== -1) {
      const raw = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      const parsed = parseEvent(raw);
      if (parsed) yield parsed;
    }
  }
}

function parseEvent(raw: string): ChatEvent | null {
  let event = "message";
  const dataLines: string[] = [];
  for (const line of raw.split("\n")) {
    if (!line || line.startsWith(":")) continue;
    const idx = line.indexOf(":");
    const field = idx === -1 ? line : line.slice(0, idx);
    const value = idx === -1 ? "" : line.slice(idx + 1).replace(/^ /, "");
    if (field === "event") event = value;
    else if (field === "data") dataLines.push(value);
  }
  if (!dataLines.length) return null;
  try {
    return { event, data: JSON.parse(dataLines.join("\n")) } as ChatEvent;
  } catch {
    return null;
  }
}
