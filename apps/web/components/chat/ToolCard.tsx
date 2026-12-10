"use client";

import { useState } from "react";
import type { ToolCallSummary } from "@/types/api";

const LABEL: Record<string, string> = {
  web_search: "웹 검색",
  web_fetch: "페이지 읽기",
  get_current_time: "시간 확인",
  memory_write: "기억 저장",
  memory_search: "기억 찾기",
};

// F4-03 진행 카드: 진행 중 → 완료/실패, 접이식
export function ToolCard({ tool }: { tool: ToolCallSummary }) {
  const [open, setOpen] = useState(false);
  const label = LABEL[tool.name] ?? tool.name;
  const icon = tool.status === "running" ? "⏳" : tool.status === "success" ? "✅" : "⚠️";
  const title = tool.status === "running" ? `${label} 중…` : tool.status === "success" ? `${label} 완료` : `${label} 실패`;
  return (
    <div className="max-w-[85%] rounded-xl border border-neutral-200 bg-neutral-50 text-sm">
      <button onClick={() => setOpen((v) => !v)} className="flex w-full items-center gap-2 px-3 py-2 text-left">
        <span className={tool.status === "running" ? "animate-pulse" : ""}>{icon}</span>
        <span className="font-medium text-neutral-700">{title}</span>
        <span className="ml-auto text-xs text-neutral-400">{open ? "▴" : "▾"}</span>
      </button>
      {open && <div className="border-t border-neutral-200 px-3 py-2 text-neutral-500">{tool.summary}</div>}
    </div>
  );
}
