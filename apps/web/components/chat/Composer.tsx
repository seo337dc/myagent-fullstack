"use client";

import { useState, type KeyboardEvent } from "react";

// 입력창: Enter 전송, Shift+Enter 줄바꿈, 응답 중엔 ■ 중단 버튼
export function Composer({ isStreaming, onSend, onStop }: { isStreaming: boolean; onSend: (t: string) => void; onStop: () => void }) {
  const [text, setText] = useState("");
  const canSend = text.trim().length > 0 && !isStreaming;

  const submit = () => {
    if (!canSend) return;
    onSend(text);
    setText("");
  };

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { // 한글 조합 중 Enter 무시
      e.preventDefault();
      submit();
    }
  };

  return (
    <div className="flex items-end gap-2 rounded-2xl border border-neutral-200 bg-white p-2 shadow-sm">
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={onKeyDown}
        rows={1}
        maxLength={8000}
        placeholder="메시지를 입력하세요…"
        className="max-h-40 flex-1 resize-none bg-transparent px-2 py-1.5 text-[15px] outline-none [field-sizing:content]"
      />
      {isStreaming ? (
        <button onClick={onStop} aria-label="중단" className="h-9 w-9 shrink-0 rounded-xl bg-neutral-900 text-white">■</button>
      ) : (
        <button onClick={submit} disabled={!canSend} aria-label="전송" className="h-9 w-9 shrink-0 rounded-xl bg-neutral-900 text-white disabled:bg-neutral-300">➤</button>
      )}
    </div>
  );
}
