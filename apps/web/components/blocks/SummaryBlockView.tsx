"use client";

import { useState } from "react";
import Markdown from "react-markdown";
import type { SummaryBlock } from "@/types/blocks";

// F5-04: 펼치기 가능한 문서 카드
export function SummaryBlockView({ block }: { block: SummaryBlock }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="w-full max-w-[85%] rounded-2xl border border-neutral-200 bg-white shadow-sm">
      <button onClick={() => setOpen((v) => !v)} className="flex w-full items-center justify-between px-4 py-3 text-left">
        <span className="text-sm font-semibold">📄 {block.title}</span>
        <span className="text-xs text-neutral-400">{open ? "접기 ▴" : "펼치기 ▾"}</span>
      </button>
      <div className={`prose-chat border-t border-neutral-100 px-4 py-3 text-sm ${open ? "" : "max-h-24 overflow-hidden [mask-image:linear-gradient(to_bottom,black_40%,transparent)]"}`}>
        <Markdown>{block.markdown}</Markdown>
      </div>
    </div>
  );
}
