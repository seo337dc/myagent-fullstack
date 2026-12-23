"use client";

import { useState } from "react";
import { BlockRenderer } from "@/components/blocks/BlockRenderer";
import { useDeletePanel, useRefreshPanel, useUpdatePanel } from "@/hooks/usePanels";
import type { Panel } from "@/types/api";
import { REFRESH_OPTIONS, refreshLabel } from "./refresh";

function ago(iso: string | null) {
  if (!iso) return "아직 없음";
  const min = Math.round((Date.now() - new Date(iso).getTime()) / 60_000);
  if (min < 1) return "방금";
  if (min < 60) return `${min}분 전`;
  return new Date(iso).toLocaleString("ko-KR", { month: "numeric", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

// F11 홈 카드 하나: 제목 + 값(블록) + 갱신 시각 + ↻ / 주기 / 삭제
export function PanelCard({ panel }: { panel: Panel }) {
  const refresh = useRefreshPanel();
  const update = useUpdatePanel();
  const remove = useDeletePanel();
  const [menu, setMenu] = useState(false);
  const busy = refresh.isPending && refresh.variables === panel.id;

  return (
    <article className="flex min-h-40 flex-col gap-2 rounded-2xl border border-neutral-200 bg-neutral-50 p-4">
      <header className="flex items-center gap-2">
        <h2 className="truncate text-sm font-semibold">{panel.title}</h2>
        <button
          onClick={() => refresh.mutate(panel.id)}
          disabled={busy}
          aria-label="지금 갱신"
          className={`ml-auto rounded px-1.5 text-neutral-500 hover:bg-neutral-200 ${busy ? "animate-spin" : ""}`}
        >↻</button>
        <button onClick={() => setMenu((v) => !v)} aria-label="패널 메뉴" className="rounded px-1.5 text-neutral-500 hover:bg-neutral-200">⋯</button>
      </header>

      {menu && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg bg-white p-2 text-xs">
          <label className="flex items-center gap-1">
            갱신
            <select
              value={panel.refresh_minutes ?? ""}
              onChange={(e) => update.mutate({ id: panel.id, body: { refresh_minutes: e.target.value ? Number(e.target.value) : null } })}
              className="rounded border border-neutral-200 px-1 py-0.5"
            >
              {REFRESH_OPTIONS.map((o) => <option key={o.label} value={o.value ?? ""}>{o.label}</option>)}
            </select>
          </label>
          <button
            onClick={() => confirm(`“${panel.title}” 패널을 지울까요?`) && remove.mutate(panel.id)}
            className="ml-auto rounded px-2 py-0.5 text-red-600 hover:bg-red-50"
          >삭제</button>
          <p className="w-full text-neutral-400">질문: {panel.prompt}</p>
        </div>
      )}

      <div className="flex min-h-0 flex-1 flex-col gap-2 text-sm [&_.shadow-sm]:shadow-none">
        {panel.status === "pending" && panel.blocks.length === 0 && (
          <p className="animate-pulse text-neutral-400">첫 값을 가져오는 중…</p>
        )}
        {panel.blocks.map((b, i) => <BlockRenderer key={i} block={b} />)}
      </div>

      {panel.status === "error" && <p className="rounded-lg bg-red-50 px-2 py-1 text-xs text-red-700">갱신 실패: {panel.error}</p>}
      {refresh.isError && refresh.variables === panel.id && (
        <p className="text-xs text-red-600">{(refresh.error as Error).message}</p>
      )}
      <footer className="text-xs text-neutral-400">
        {ago(panel.last_refreshed_at)} · {refreshLabel(panel.refresh_minutes)}
      </footer>
    </article>
  );
}
