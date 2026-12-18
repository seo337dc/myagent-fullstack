"use client";

import Link from "next/link";
import { usePages } from "@/hooks/usePages";

// F12 /p: 만든 페이지 목록
export function PageList() {
  const { data, isLoading, isError, error, refetch } = usePages();
  return (
    <div className="mx-auto flex h-full w-full max-w-3xl flex-col gap-4 overflow-y-auto p-4 md:p-8">
      <h1 className="text-xl font-bold">페이지</h1>
      <p className="text-xs text-neutral-500">대화창에서 “제주 여행 계획 페이지 만들어 줘”처럼 말하면 웹페이지로 만들어져요.</p>
      {isLoading && <p className="text-sm text-neutral-500">불러오는 중…</p>}
      {isError && (
        <div className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
          {error.message} <button onClick={() => refetch()} className="ml-2 underline">다시 시도</button>
        </div>
      )}
      {data?.length === 0 && (
        <p className="rounded-xl border border-dashed border-neutral-300 p-8 text-center text-sm text-neutral-500">만든 페이지가 없어요.</p>
      )}
      <ul className="flex flex-col gap-2">
        {data?.map((p) => (
          <li key={p.id}>
            <Link href={`/p/${p.id}`} className="flex items-center gap-3 rounded-xl border border-neutral-200 bg-white px-4 py-3 hover:bg-neutral-50">
              <span>📄</span>
              <span className="truncate text-sm font-medium">{p.title}</span>
              <span className="ml-auto shrink-0 text-xs text-neutral-400">{new Date(p.created_at).toLocaleString("ko-KR")}</span>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
