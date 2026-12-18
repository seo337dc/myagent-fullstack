"use client";

import { useCallback, useRef, useState } from "react";
import { API_URL, stopMessage, toApiError } from "@/lib/api";
import { readSSE } from "@/lib/sse";
import type { Message } from "@/types/api";
import type { Block } from "@/types/blocks";
import type { ChatEvent } from "@/types/events";

type StreamError = { code: string; message: string; retryable: boolean; text: string };

/**
 * 이번 세션에 보낸 메시지(낙관적 user + 스트리밍 assistant)를 관리.
 * 과거 메시지는 useMessages(A2)가 담당하고, 화면에서 [...과거, ...live]로 합친다.
 */
export function useChatStream(projectId?: string | null) {
  const [live, setLive] = useState<Message[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<StreamError | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const assistantIdRef = useRef<string | null>(null);

  const patchAssistant = (id: string, fn: (m: Message) => Message) =>
    setLive((prev) => prev.map((m) => (m.id === id ? fn(m) : m)));

  const send = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || isStreaming) return; // F1-02 빈 메시지 차단
      setError(null);
      setIsStreaming(true);

      const now = new Date().toISOString();
      const clientId = `tmp-${crypto.randomUUID()}`;
      const tmpAssistantId = `tmp-a-${crypto.randomUUID()}`;
      setLive((prev) => [
        ...prev,
        { id: clientId, role: "user", blocks: [{ type: "text", text: trimmed }], status: "complete", tool_calls: [], created_at: now },
        { id: tmpAssistantId, role: "assistant", blocks: [], status: "streaming", tool_calls: [], created_at: now },
      ]);

      const controller = new AbortController();
      abortRef.current = controller;
      let assistantId = tmpAssistantId;

      try {
        const res = await fetch(`${API_URL}/chat/stream`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: trimmed, client_id: clientId, project_id: projectId ?? undefined }),
          signal: controller.signal,
        });
        if (!res.ok || !res.body) throw await toApiError(res);

        // 헤더로 실제 id 받아서 낙관적 id 교체
        const userId = res.headers.get("X-User-Message-Id");
        const realAssistantId = res.headers.get("X-Message-Id");
        if (realAssistantId) {
          assistantIdRef.current = realAssistantId;
          setLive((prev) =>
            prev.map((m) =>
              m.id === clientId && userId ? { ...m, id: userId } : m.id === tmpAssistantId ? { ...m, id: realAssistantId } : m,
            ),
          );
          assistantId = realAssistantId;
        }

        for await (const ev of readSSE(res.body)) {
          applyEvent(ev, assistantId, patchAssistant, (e) => setError({ ...e, text: trimmed }));
        }
      } catch (e) {
        if ((e as Error).name === "AbortError") {
          patchAssistant(assistantId, (m) => ({ ...m, status: "stopped" }));
        } else {
          const err = e as { code?: string; message?: string };
          patchAssistant(assistantId, (m) => ({ ...m, status: "error" }));
          setError({ code: err.code ?? "NETWORK_ERROR", message: err.message ?? "연결이 끊겼어요.", retryable: true, text: trimmed });
        }
      } finally {
        setIsStreaming(false);
        abortRef.current = null;
        assistantIdRef.current = null;
      }
    },
    [isStreaming, projectId],
  );

  // F1-06: 서버에 중단 요청(A4) + 내 연결도 끊기
  const stop = useCallback(async () => {
    const id = assistantIdRef.current;
    if (id) await stopMessage(id).catch(() => {});
    abortRef.current?.abort();
  }, []);

  const retry = useCallback(() => {
    if (error) send(error.text);
  }, [error, send]);

  return { live, isStreaming, error, send, stop, retry };
}

function applyEvent(
  ev: ChatEvent,
  id: string,
  patch: (id: string, fn: (m: Message) => Message) => void,
  onError: (e: { code: string; message: string; retryable: boolean }) => void,
) {
  switch (ev.event) {
    case "tool_start":
      patch(id, (m) => ({
        ...m,
        tool_calls: [...m.tool_calls, { id: ev.data.id, name: ev.data.name, status: "running", summary: ev.data.input_summary }],
      }));
      break;
    case "tool_result":
      patch(id, (m) => ({
        ...m,
        tool_calls: m.tool_calls.map((t) => (t.id === ev.data.id ? { ...t, status: ev.data.status, summary: ev.data.summary } : t)),
      }));
      break;
    case "text_delta":
      patch(id, (m) => {
        const blocks = [...m.blocks];
        const cur = blocks[ev.data.block_index];
        blocks[ev.data.block_index] = { type: "text", text: (cur?.type === "text" ? cur.text : "") + ev.data.text };
        return { ...m, blocks };
      });
      break;
    case "block":
      patch(id, (m) => {
        const blocks: Block[] = [...m.blocks];
        blocks[ev.data.block_index] = ev.data.block; // block_index 순서 보장
        return { ...m, blocks };
      });
      break;
    case "done":
      patch(id, (m) => ({ ...m, status: ev.data.status === "stopped" ? "stopped" : "complete" }));
      break;
    case "error":
      patch(id, (m) => ({ ...m, status: "error" }));
      onError(ev.data);
      break;
  }
}
