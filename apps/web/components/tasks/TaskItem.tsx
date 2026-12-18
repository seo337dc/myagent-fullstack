"use client";

import { useState } from "react";
import type { ScheduledTask } from "@/types/api";
import { useDeleteTask, useRunTask, useTaskRuns, useUpdateTask } from "@/hooks/useTasks";
import { fmt, RUN_LABEL, scheduleText, STATUS_LABEL } from "./format";

// 예약 작업 한 줄: 일시정지/재개, 지금 실행, 삭제, 최근 실행 펼치기
export function TaskItem({ task }: { task: ScheduledTask }) {
  const [open, setOpen] = useState(false);
  const update = useUpdateTask();
  const del = useDeleteTask();
  const run = useRunTask();
  const runs = useTaskRuns(task.id, open);
  const busy = update.isPending || del.isPending || run.isPending;
  const btn = "rounded-lg border border-neutral-200 px-2.5 py-1 text-xs hover:bg-neutral-50 disabled:opacity-50";
  const err = (update.error ?? del.error ?? run.error) as Error | null;

  return (
    <li className="rounded-xl border border-neutral-200 bg-white p-4">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">{task.name}</span>
        <span className={`rounded-full px-2 py-0.5 text-xs ${task.status === "active" ? "bg-green-50 text-green-700" : "bg-neutral-100 text-neutral-600"}`}>
          {STATUS_LABEL[task.status]}
        </span>
        <div className="ml-auto flex gap-1.5">
          {task.status !== "done" && (
            <button disabled={busy} className={btn} onClick={() => update.mutate({ id: task.id, body: { status: task.status === "active" ? "paused" : "active" } })}>
              {task.status === "active" ? "일시정지" : "재개"}
            </button>
          )}
          <button disabled={busy} className={btn} onClick={() => run.mutate(task.id, { onSuccess: () => setOpen(true) })}>지금 실행</button>
          <button
            disabled={busy}
            className={`${btn} text-red-600`}
            onClick={() => { if (window.confirm(`'${task.name}' 작업을 삭제할까요?`)) del.mutate(task.id); }}
          >삭제</button>
        </div>
      </div>
      <p className="mt-1 line-clamp-2 text-sm text-neutral-600">{task.prompt}</p>
      <p className="mt-2 text-xs text-neutral-500">
        {scheduleText(task)} · 다음 {task.status === "active" ? fmt(task.next_run_at) : "-"} · 마지막 {fmt(task.last_run_at)}
      </p>
      {err && <p className="mt-2 text-xs text-red-600">{err.message}</p>}
      <button className="mt-2 text-xs text-neutral-500 underline" onClick={() => setOpen((v) => !v)}>
        {open ? "최근 실행 접기" : "최근 실행 보기"}
      </button>
      {open && (
        <div className="mt-2 rounded-lg bg-neutral-50 p-3 text-sm">
          {runs.isPending && <p className="text-neutral-500">불러오는 중…</p>}
          {runs.isError && <p className="text-red-600">{(runs.error as Error).message}</p>}
          {runs.data?.length === 0 && <p className="text-neutral-500">아직 실행 기록이 없어요.</p>}
          <ul className="flex flex-col gap-1.5">
            {runs.data?.map((r) => (
              <li key={r.id} className="flex gap-2">
                <span className="shrink-0 text-xs text-neutral-500">{fmt(r.started_at)}</span>
                <span className={`shrink-0 text-xs ${r.status === "success" ? "text-green-700" : r.status === "error" ? "text-red-600" : "text-amber-600"}`}>{RUN_LABEL[r.status]}</span>
                <span className="line-clamp-2 text-neutral-700">{r.summary}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </li>
  );
}
