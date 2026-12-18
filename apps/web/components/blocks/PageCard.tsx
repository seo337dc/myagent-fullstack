import Link from "next/link";
import type { PageBlock } from "@/types/blocks";

// F12: 채팅 안의 페이지 카드 → /p/[id] 로 이동
export function PageCard({ block }: { block: PageBlock }) {
  return (
    <Link href={`/p/${block.page_id}`}
          className="flex max-w-[85%] items-center gap-3 rounded-2xl border border-neutral-200 bg-white px-4 py-3 shadow-sm hover:bg-neutral-50">
      <span className="text-2xl">📄</span>
      <span className="flex min-w-0 flex-col">
        <span className="truncate text-sm font-medium">{block.title}</span>
        <span className="text-xs text-neutral-500">페이지 열기</span>
      </span>
    </Link>
  );
}
