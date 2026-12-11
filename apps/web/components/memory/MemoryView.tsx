"use client";

import { useEffect, useState } from "react";
import type { MemoryCategory } from "@/types/api";
import { useMemories } from "@/hooks/useMemories";
import { CATEGORY_LABEL } from "./labels";
import { MemoryItem } from "./MemoryItem";

// S2 기억 관리: 필터 칩 + 의미 검색 + 목록 (편집·삭제)
export function MemoryView() {
  const [category, setCategory] = useState<MemoryCategory | null>(null);
  const [input, setInput] = useState("");
  const [q, setQ] = useState("");

  // 타이핑이 멈추고 0.4초 뒤에 검색 (debounce)
  useEffect(() => {
    const t = setTimeout(() => setQ(input.trim()), 400);
    return () => clearTimeout(t);
  }, [input]);

  const { items, counts, isLoading, isError, error, refetch, hasNextPage, fetchNextPage, isFetchingNextPage } =
    useMemories(category, q);
  const total = counts ? Object.values(counts).reduce((a, b) => a + b, 0) : 0;

  const chip = (active: boolean) =>
    `rounded-full px-3 py-1 text-sm ${active ? "bg-neutral-900 text-white" : "bg-white text-neutral-700 border border-neutral-200 hover:bg-neutral-50"}`;

  return (
    <div className="mx-auto flex h-full w-full max-w-3xl flex-col gap-4 overflow-y-auto p-4 md:p-8">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-xl font-bold">기억</h1>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="🔎 기억 검색 (뜻으로 찾아요)"
          className="ml-auto w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm outline-none focus:border-neutral-500 sm:w-72"
        />
      </div>

      <div className="flex flex-wrap gap-2">
        <button className={chip(category === null)} onClick={() => setCategory(null)}>전체 {total}</button>
        {(Object.keys(CATEGORY_LABEL) as MemoryCategory[]).map((c) => (
          <button key={c} className={chip(category === c)} onClick={() => setCategory(c)}>
            {CATEGORY_LABEL[c]} {counts?.[c] ?? 0}
          </button>
        ))}
      </div>

      {isLoading && <p className="text-sm text-neutral-500">불러오는 중…</p>}
      {isError && (
        <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error.message} <button onClick={() => refetch()} className="ml-2 underline">다시 시도</button>
        </div>
      )}
      {!isLoading && !isError && items.length === 0 && (
        <p className="rounded-xl border border-dashed border-neutral-300 p-8 text-center text-sm text-neutral-500">
          {q ? "비슷한 기억이 없어요." : "아직 기억한 게 없어요. 대화하면 자동으로 쌓여요."}
        </p>
      )}

      <ul className="flex flex-col gap-2">
        {items.map((m) => <MemoryItem key={m.id} memory={m} />)}
      </ul>

      {hasNextPage && (
        <button onClick={() => fetchNextPage()} disabled={isFetchingNextPage}
          className="self-center rounded-lg px-4 py-2 text-sm text-neutral-600 hover:bg-neutral-200">
          {isFetchingNextPage ? "불러오는 중…" : "더 보기"}
        </button>
      )}
    </div>
  );
}
