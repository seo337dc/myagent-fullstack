"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useDeletePage, usePage } from "@/hooks/usePages";

// F12 /p/[id]: 저장된 HTML을 sandbox iframe으로 보여 준다.
// sandbox=""(allow-scripts 없음) → 서버 정리를 빠져나간 스크립트가 있어도 실행 안 됨, 우리 앱 쿠키·DOM 접근 불가.
export function PageViewer({ id }: { id: string }) {
  const { data, isLoading, isError, error } = usePage(id);
  const del = useDeletePage();
  const router = useRouter();

  if (isLoading) return <p className="p-8 text-sm text-neutral-500">불러오는 중…</p>;
  if (isError || !data)
    return (
      <div className="p-8 text-sm">
        <p className="text-red-700">{error?.message ?? "페이지를 찾을 수 없어요."}</p>
        <Link href="/p" className="mt-2 inline-block underline">페이지 목록으로</Link>
      </div>
    );

  return (
    <div className="flex h-full w-full flex-col">
      <div className="flex items-center gap-3 border-b border-neutral-200 bg-white px-4 py-2">
        <Link href="/p" className="text-sm text-neutral-500 hover:underline">← 페이지</Link>
        <h1 className="truncate text-sm font-semibold">{data.title}</h1>
        <button
          onClick={() => del.mutate(id, { onSuccess: () => router.push("/p") })}
          className="ml-auto rounded-lg border border-neutral-200 px-2 py-1 text-xs text-red-600 hover:bg-red-50">
          삭제
        </button>
      </div>
      <iframe title={data.title} srcDoc={data.html} sandbox="" referrerPolicy="no-referrer"
              className="w-full flex-1 border-0 bg-white" />
    </div>
  );
}
