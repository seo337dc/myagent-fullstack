"use client";

import { useState } from "react";
import type { Memory, MemoryCategory } from "@/types/api";
import { useDeleteMemory, useUpdateMemory } from "@/hooks/useMemories";
import { CATEGORY_LABEL, SOURCE_LABEL, shortDate } from "./labels";

// 기억 카드 한 장: 보기 ↔ 편집, 삭제는 확인 모달
export function MemoryItem({ memory }: { memory: Memory }) {
  const [editing, setEditing] = useState(false);
  const [content, setContent] = useState(memory.content);
  const [category, setCategory] = useState<MemoryCategory>(memory.category);
  const [confirming, setConfirming] = useState(false);
  const update = useUpdateMemory();
  const remove = useDeleteMemory();

  const save = () => {
    const body = {
      ...(content.trim() !== memory.content ? { content: content.trim() } : {}),
      ...(category !== memory.category ? { category } : {}),
    };
    if (!Object.keys(body).length) return setEditing(false);
    update.mutate({ id: memory.id, body }, { onSuccess: () => setEditing(false) });
  };

  return (
    <li className="rounded-xl border border-neutral-200 bg-white p-4">
      {editing ? (
        <div className="flex flex-col gap-2">
          <textarea
            value={content}
            onChange={(e) => setContent(e.target.value)}
            rows={2}
            maxLength={1000}
            className="w-full resize-none rounded-lg border border-neutral-300 p-2 text-sm outline-none focus:border-neutral-500"
          />
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value as MemoryCategory)}
              className="rounded-lg border border-neutral-300 px-2 py-1 text-sm"
            >
              {Object.entries(CATEGORY_LABEL).map(([v, l]) => (
                <option key={v} value={v}>{l}</option>
              ))}
            </select>
            <div className="ml-auto flex gap-2">
              <button onClick={() => { setEditing(false); setContent(memory.content); setCategory(memory.category); }}
                className="rounded-lg px-3 py-1 text-sm text-neutral-600 hover:bg-neutral-100">취소</button>
              <button onClick={save} disabled={!content.trim() || update.isPending}
                className="rounded-lg bg-neutral-900 px-3 py-1 text-sm text-white disabled:opacity-40">
                {update.isPending ? "저장 중…" : "저장"}
              </button>
            </div>
          </div>
          {update.error && <p className="text-xs text-red-600">{update.error.message}</p>}
        </div>
      ) : (
        <div className="flex items-start gap-3">
          <p className="flex-1 text-sm leading-relaxed">{memory.content}</p>
          <div className="shrink-0 text-right text-xs text-neutral-500">
            <div>{CATEGORY_LABEL[memory.category]} · {shortDate(memory.updated_at)}</div>
            <div className="mt-0.5 text-neutral-400">
              {SOURCE_LABEL[memory.source]}
              {memory.score != null && ` · ${Math.round(memory.score * 100)}%`}
            </div>
            <div className="mt-2 flex justify-end gap-1">
              <button onClick={() => setEditing(true)} className="rounded px-2 py-0.5 hover:bg-neutral-100">편집</button>
              <button onClick={() => setConfirming(true)} className="rounded px-2 py-0.5 text-red-600 hover:bg-red-50">삭제</button>
            </div>
          </div>
        </div>
      )}

      {confirming && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 p-4" onClick={() => setConfirming(false)}>
          <div className="w-full max-w-sm rounded-2xl bg-white p-5 shadow-xl" onClick={(e) => e.stopPropagation()}>
            <p className="font-medium">이 기억을 지울까요?</p>
            <p className="mt-2 rounded-lg bg-neutral-50 p-2 text-sm text-neutral-600">{memory.content}</p>
            <p className="mt-2 text-xs text-neutral-500">지우면 되돌릴 수 없어요.</p>
            <div className="mt-4 flex justify-end gap-2">
              <button onClick={() => setConfirming(false)} className="rounded-lg px-3 py-1.5 text-sm hover:bg-neutral-100">취소</button>
              <button
                onClick={() => remove.mutate(memory.id, { onSuccess: () => setConfirming(false) })}
                disabled={remove.isPending}
                className="rounded-lg bg-red-600 px-3 py-1.5 text-sm text-white disabled:opacity-40"
              >
                {remove.isPending ? "지우는 중…" : "삭제"}
              </button>
            </div>
          </div>
        </div>
      )}
    </li>
  );
}
